FROM nginx:1.27-alpine
COPY default.conf /etc/nginx/conf.d/default.conf
COPY init-upstream.sh /docker-entrypoint.d/40-init-upstream.sh
COPY switch-color.sh /usr/local/bin/switch-color
# sed strips Windows line endings in case the repo was checked out with CRLF.
RUN sed -i 's/\r$//' /docker-entrypoint.d/40-init-upstream.sh /usr/local/bin/switch-color \
 && chmod +x /docker-entrypoint.d/40-init-upstream.sh /usr/local/bin/switch-color
