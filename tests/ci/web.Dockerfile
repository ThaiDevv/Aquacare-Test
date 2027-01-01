# Đóng gói web đã build. Context là thư mục web/dist.
FROM nginx:1.29-alpine
COPY <<EOF /etc/nginx/conf.d/default.conf
server {
    listen 80;
    root /usr/share/nginx/html;
    location / {
        try_files \$uri \$uri/ /index.html;
    }
}
EOF
COPY . /usr/share/nginx/html
