"""Start the service: python3 -m alcovia"""

import argparse
import os

from .dispatch import Service
from .server import make_server


def main():
    parser = argparse.ArgumentParser(description="Alcovia tool service")
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--log-path", default=None)
    options = parser.parse_args()

    service = Service(options.data_dir, options.log_path)
    server = make_server(service, options.host, options.port)
    host, port = server.server_address[:2]
    print(f"Alcovia tools listening on http://{host}:{port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
