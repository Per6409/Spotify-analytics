import os
from dotenv import load_dotenv


def main():
    load_dotenv()
    from seed_dev_data import main as seed_main

    seed_main()

    import app as flask_app

    flask_app._maybe_start_scheduler()

    host = os.getenv('APP_HOST', '0.0.0.0')
    port = int(os.getenv('APP_PORT', '8000'))
    flask_app.log.info('Starting Flask dev server via dev_runner on http://%s:%s', host, port)
    flask_app.app.run(host=host, port=port)


if __name__ == '__main__':
    main()
