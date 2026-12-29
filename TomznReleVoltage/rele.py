import tinytuya
import base64
import time
import threading


DEVICE_ID = ""
devices = tinytuya.find_device(dev_id=DEVICE_ID)
IP = devices['ip']
LOCAL_KEY = ""

VOLTAGE_DP = "6"
HEARTBEAT_INTERVAL = 10


def decode_voltage(value: str) -> float:
    """Decode voltage value from Tuya Base64 payload."""
    raw = base64.b64decode(value)
    return int.from_bytes(raw[:2], byteorder="big") / 10


def online_worker(device, stop_event):
    while not stop_event.is_set():
        try:
            device.set_value('35', 'online', nowait=True)
        except Exception as error:
            print(f"Online error: {error}")

        stop_event.wait(3)


def main():
    device = tinytuya.OutletDevice(
        dev_id=DEVICE_ID,
        address=IP,
        local_key=LOCAL_KEY,
        version=3.5
    )

    device.set_socketPersistent(True)
    device.send(device.generate_payload(tinytuya.DP_QUERY))

    stop_event = threading.Event()

    online_thread = threading.Thread(
        target=online_worker,
        args=(device, stop_event),
        daemon=True
    )

    online_thread.start()

    last_heartbeat = time.monotonic()

    try:
        while True:
            try:
                data = device.receive()

                if data and "dps" in data:
                    voltage = data["dps"].get(VOLTAGE_DP)

                    if voltage is not None:
                        print(f"VOLTAGE:{decode_voltage(voltage)}")

                if time.monotonic() - last_heartbeat >= HEARTBEAT_INTERVAL:
                    device.send(
                        device.generate_payload(tinytuya.HEART_BEAT)
                    )
                    last_heartbeat = time.monotonic()

            except (ValueError, TypeError, KeyError) as error:
                print(f"Decode error: {error}")

    except KeyboardInterrupt:
        pass

    finally:
        stop_event.set()
        online_thread.join()
        device.close()


if __name__ == "__main__":
    main()