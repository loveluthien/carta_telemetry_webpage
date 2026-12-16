This is `plotly`-`dash` server for visualizing CARTA telemetry data.

1. The `dash` app runs inside a Docker container, where the `Dockerfile` starts `gunicorn` automatically as the container `CMD`. To build the Docker image, run `docker build -t carta_telemetry .` under the cloned folder.
2. Run the Docker container with automatic restart on reboot:
   `docker run -d --restart unless-stopped -p 45xx:8051 --name carta_telemetry_container carta_telemetry`
3. If updating an already-running container (built with the `gunicorn` `CMD`) to auto-restart after host reboots, run `docker update --restart unless-stopped carta_telemetry_container`, and on Linux ensure the Docker service starts on boot (`sudo systemctl enable docker.service containerd.service`).

If the linux needs `sudo`, see [Manage Docker as a non-root user](https://docs.docker.com/engine/install/linux-postinstall/).
Adding `url_base_pathname="/app_position/"` in the `dash.Dash` if using `Nginx` and it's `proxy_pass`. For example `http:url/app_position`.