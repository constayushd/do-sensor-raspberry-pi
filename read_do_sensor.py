import serial
import struct
import time

PORT = "/dev/ttyUSB0"
BAUDRATE = 4800
SLAVE_ID = 1


def modbus_crc(data):
    crc = 0xFFFF

    for byte in data:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc >>= 1
                crc ^= 0xA001
            else:
                crc >>= 1

    return crc


def read_registers(ser, start_address, register_count):
    request = bytes([
        SLAVE_ID,
        0x03,
        (start_address >> 8) & 0xFF,
        start_address & 0xFF,
        (register_count >> 8) & 0xFF,
        register_count & 0xFF
    ])

    crc = modbus_crc(request)

    request += bytes([
        crc & 0xFF,
        (crc >> 8) & 0xFF
    ])

    ser.reset_input_buffer()
    ser.write(request)
    time.sleep(0.2)

    response = ser.read(5 + register_count * 2)

    print("Raw response:", response.hex())

    if len(response) < 5:
        raise Exception("No/invalid response from sensor")

    if response[1] & 0x80:
        raise Exception(f"Modbus error: {response.hex()}")

    return response[3:-2]


with serial.Serial(
    port=PORT,
    baudrate=BAUDRATE,
    bytesize=8,
    parity="N",
    stopbits=1,
    timeout=2
) as ser:

    while True:
        try:
            data = read_registers(
                ser,
                start_address=0x0000,
                register_count=6
            )

            saturation = struct.unpack(">f", data[0:4])[0]
            do_mg_l = struct.unpack(">f", data[4:8])[0]
            temperature = struct.unpack(">f", data[8:12])[0]

            print(f"DO Saturation    : {saturation:.2f} %")
            print(f"DO Concentration : {do_mg_l:.2f} mg/L")
            print(f"Temperature      : {temperature:.2f} C")
            print("-" * 40)

        except Exception as e:
            print("Error:", e)

        time.sleep(2)