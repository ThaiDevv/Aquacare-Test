# Đóng gói web đã build. Context là thư mục web/dist.
# Web được build với địa chỉ giả http://kong.invalid. Nginx đổi nó thành địa chỉ trình duyệt đang mở
# rồi chuyển /api và /ws sang Kong cùng cụm, nên một image dùng được cho mọi cụm.
FROM nginx:1.29-alpine
COPY <<'EOF' /etc/nginx/conf.d/default.conf
map $http_upgrade $ket_noi {
    default upgrade;
    ''      close;
}
server {
    listen 80;
    root /usr/share/nginx/html;
    resolver 127.0.0.11;
    set $kong http://api-gateway:8000;
    location ~ ^/(api|ws)/ {
        proxy_pass $kong;
        proxy_http_version 1.1;
        proxy_set_header Host $http_host;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection $ket_noi;
        proxy_read_timeout 1h;
    }
    location / {
        try_files $uri $uri/ /index.html;
        sub_filter_types application/javascript text/javascript;
        sub_filter_once off;
        sub_filter 'http://kong.invalid' '$scheme://$http_host';
    }
}
EOF
COPY . /usr/share/nginx/html
