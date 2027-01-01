#!/bin/bash
# Quản lý bản dùng thử trên máy CI.
#   bash dung-thu.sh deploy <thẻ>     sao lưu CSDL rồi bật thẻ mới
#   bash dung-thu.sh quay-lui <thẻ>   bỏ thẻ hỏng, bật lại thẻ chạy tốt gần nhất
#   bash dung-thu.sh chot <thẻ>       ghi nhận thẻ chạy tốt, chỉ giữ 3 thẻ gần nhất
# Cần biến KHO (thư mục lưu) và TEP_ENV (tệp mật khẩu của bản dùng thử).
set -euo pipefail
: "${KHO:?}" "${TEP_ENV:?}"

CUM=aquacare-dung-thu
THE_NAY=$2
SAO_LUU=$KHO/sao-luu/truoc-$THE_NAY

dc() {  # dc <thẻ> <lệnh compose...>
    local the=$1; shift
    (cd "$KHO/$the" && THE=$the CONG_KONG=18000 CONG_WEB=18080 \
        docker compose -p $CUM --env-file "$TEP_ENV" -f docker-compose.yml -f tests/ci/compose.ci.yml "$@")
}
bat() { dc "$1" up -d --wait --wait-timeout 240 --remove-orphans; }
pg() { docker exec -i $CUM-postgres-1 "$@"; }
the_tot() { tail -n 1 "$KHO/lich-su" 2>/dev/null || true; }
cau_truc() { pg pg_dump -U postgres --schema-only postgres | grep -vE '^\\(un)?restrict' | sha256sum; }

deploy() {
    local cu; cu=$(the_tot)
    mkdir -p "$KHO/$THE_NAY/tests/ci" "$KHO/sao-luu"
    git archive HEAD docker-compose.yml infra db services/docker-compose.java.yml services/docker-compose.python.yml \
        | tar -x -C "$KHO/$THE_NAY"
    cp tests/ci/compose.ci.yml "$KHO/$THE_NAY/tests/ci/"
    if [ -n "$cu" ]; then
        echo "Sao lưu CSDL của bản $cu"
        dc "$cu" up -d --wait postgres
        (umask 077; pg pg_dump -U postgres -Fc --create postgres > "$SAO_LUU.dump")
        cau_truc > "$SAO_LUU.cau-truc"
    fi
    echo "Bật bản $THE_NAY"
    bat "$THE_NAY"
}

quay_lui() {
    local cu; cu=$(the_tot)
    if [ -z "$cu" ]; then
        echo "Chưa có bản nào chạy tốt để quay lui. Tắt bản dùng thử."
        dc "$THE_NAY" down
        return
    fi
    echo "Quay lui từ $THE_NAY về $cu"
    dc "$THE_NAY" stop
    dc "$cu" up -d --wait postgres
    if [ -f "$SAO_LUU.cau-truc" ] && [ "$(cau_truc)" != "$(cat "$SAO_LUU.cau-truc")" ]; then
        echo "Cấu trúc CSDL đã đổi, khôi phục từ bản sao lưu"
        pg pg_restore -U postgres -d template1 --clean --if-exists --create < "$SAO_LUU.dump"
    fi
    bat "$cu"
    echo "Đã quay lui về $cu"
}

chot() {
    { grep -vx "$THE_NAY" "$KHO/lich-su" 2>/dev/null || true; echo "$THE_NAY"; } | tail -n 3 > "$KHO/lich-su.moi"
    mv "$KHO/lich-su.moi" "$KHO/lich-su"
    docker images --format '{{.Repository}}:{{.Tag}}' --filter 'reference=aquacare-ci/*' | while read -r anh; do
        grep -qx "${anh##*:}" "$KHO/lich-su" || docker rmi "$anh" > /dev/null
    done
    for d in "$KHO"/*/; do
        d=$(basename "$d")
        [ "$d" = sao-luu ] || grep -qx "$d" "$KHO/lich-su" || rm -rf "${KHO:?}/$d"
    done
    find "$KHO/sao-luu" -type f -mtime +14 -delete
    echo "Đang chạy $THE_NAY. Các thẻ giữ lại: $(tr '\n' ' ' < "$KHO/lich-su")"
}

case $1 in
    deploy) deploy ;;
    quay-lui) quay_lui ;;
    chot) chot ;;
    *) echo "Không có lệnh $1"; exit 2 ;;
esac
