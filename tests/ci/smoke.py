"""Smoke test cho một cụm AquaCare đang chạy, theo TEST-PLAN mục 12.

Dùng: python smoke.py <tệp env của cụm> <tệp junit xuất ra> [--ghi]
--ghi chạy thêm ca có tạo dữ liệu, chỉ dùng cho hệ thống tạm.
"""
import json
import re
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

KONG = "http://api-gateway:8000/api/v1"
SERVICE = {
    "svc-identity": 8081, "svc-pond-config": 8082, "svc-iot-device": 8083,
    "svc-feeding-vision": 8084, "svc-ai-rag": 8085, "svc-commerce-ops": 8086,
    "svc-notification": 8087,
}


def goi(url, body=None, token=None):
    """Gửi một request, trả về (mã HTTP, nội dung JSON)."""
    dau = {"Content-Type": "application/json"}
    if token:
        dau["Authorization"] = "Bearer " + token
    du_lieu = json.dumps(body).encode() if body else None
    try:
        with urllib.request.urlopen(urllib.request.Request(url, du_lieu, dau), timeout=10) as r:
            ma, chu = r.status, r.read()
    except urllib.error.HTTPError as e:
        ma, chu = e.code, e.read()
    except OSError:
        return 0, None  # không kết nối được
    try:
        return ma, json.loads(chu)
    except ValueError:
        return ma, None


def tai(duong_dan):
    with urllib.request.urlopen("http://web" + duong_dan, timeout=10) as r:
        return r.read().decode()


def mo_web():
    """Trang web mở được và gọi API của đúng cụm này, không gọi sang cụm khác."""
    can, js = set(re.findall(r"[\w-]+\.js\b", tai("/"))), {}
    while can - js.keys():  # tệp JS gọi tiếp tệp JS khác
        ten = (can - js.keys()).pop()
        js[ten] = tai("/assets/" + ten)
        can |= set(re.findall(r"/([\w-]+-[\w-]{8}\.js)\b", js[ten]))
    chu = "".join(js.values())
    assert "kong.invalid" not in chu and "http://web" in chu, "web chưa trỏ về API của cụm này"
    ma, _ = goi("http://web/api/v1/ponds")
    assert ma == 401, f"gọi API qua web trả {ma}, cần 401 của Kong"


def dang_nhap(vai_tro):
    ma, tl = goi(KONG + "/auth/login",
                 {"email": vai_tro.lower() + "@aquacare.local", "password": MAT_KHAU})
    assert ma == 200, f"đăng nhập {vai_tro} trả {ma}"
    assert tl["role"] == vai_tro, f"vai trò trả về là {tl['role']}"
    return tl["accessToken"]


def suc_khoe():
    hong = {t: goi(f"http://{t}:{c}/health/ready")[0] for t, c in SERVICE.items()}
    hong = {t: ma for t, ma in hong.items() if ma != 200}
    assert not hong, f"service chưa sẵn sàng: {hong}"


def khong_token():
    ma, _ = goi(KONG + "/ponds")
    assert ma == 401, f"gọi /ponds không token trả {ma}, cần 401"


def goi_cong_khai():
    ma, tl = goi(KONG + "/packages")
    # svc-commerce-ops chưa có chức năng này nên tạm nhận 404 của service.
    # 404 do Kong thiếu route thì vẫn là hỏng. Có chức năng rồi thì chỉ nhận 200.
    cua_kong = "no Route matched" in str(tl)
    assert ma == 200 or (ma == 404 and not cua_kong), f"GET /packages trả {ma}: {tl}"


def danh_sach_ao():
    ma, _ = goi(KONG + "/ponds", token=dang_nhap("CUSTOMER"))
    assert ma == 200, f"CUSTOMER xem danh sách ao trả {ma}"


def cheo_ao():
    chu = {}
    for ten, mac in (("a", "A1:B2:C3:D4:E5:F6"), ("b", "B1:B2:C3:D4:E5:F6")):
        tk = {"email": f"chu-ao-{ten}@example.com", "password": MAT_KHAU}
        ma, tl = goi(KONG + "/auth/login", tk)
        if ma != 200:  # lần chạy đầu, chưa có tài khoản
            ma, _ = goi(KONG + "/auth/register", {**tk, "fullName": "Chủ ao " + ten})
            assert ma == 201, f"đăng ký chủ ao {ten} trả {ma}"
            ma, tl = goi(KONG + "/auth/login", tk)
        token = tl["accessToken"]
        da_co = goi(KONG + "/ponds", token=token)[1]
        if da_co:
            ao = da_co[0]
        else:
            ma, ao = goi(KONG + "/ponds", {"pondName": "Ao " + ten, "pondType": "COMMERCIAL",
                                           "deviceMac": mac}, token)
            assert ma == 201, f"tạo ao {ten} trả {ma}: {ao}"
        chu[ten] = (token, ao["id"])

    ma, ds = goi(KONG + "/ponds", token=chu["a"][0])
    assert ma == 200 and [x["id"] for x in ds] == [chu["a"][1]], f"chủ A phải chỉ thấy ao A: {ds}"
    ma, _ = goi(KONG + "/ponds/" + chu["a"][1], token=chu["b"][0])
    assert ma == 403, f"chủ B đọc ao của A trả {ma}, cần 403"


CA = [
    ("1. 7 service đều sẵn sàng", suc_khoe),
    ("1b. Trang web mở được và gọi đúng API", mo_web),
    ("2a. Không token thì Kong trả 401", khong_token),
    ("2b. GET /packages không cần token", goi_cong_khai),
    ("3a. CUSTOMER đăng nhập được", lambda: dang_nhap("CUSTOMER")),
    ("3b. ADMIN đăng nhập được", lambda: dang_nhap("ADMIN")),
    ("4. CUSTOMER xem được danh sách ao", danh_sach_ao),
]

if __name__ == "__main__":
    if "--ghi" in sys.argv:
        CA.append(("5. Chủ ao không thấy ao của người khác", cheo_ao))
    with open(sys.argv[1], encoding="utf-8") as f:
        MAT_KHAU = dict(d.rstrip("\n").split("=", 1) for d in f if "=" in d)["SEED_USER_PASSWORD"]

    bo = ET.Element("testsuite", name="smoke", tests=str(len(CA)))
    so_hong = 0
    for ten, ham in CA:
        ca = ET.SubElement(bo, "testcase", classname="smoke", name=ten)
        try:
            ham()
            print("ĐẠT ", ten)
        except Exception as e:
            so_hong += 1
            ET.SubElement(ca, "failure", message=str(e)).text = repr(e)
            print("HỎNG", ten, "-", e)
    bo.set("failures", str(so_hong))
    ET.ElementTree(bo).write(sys.argv[2], encoding="utf-8", xml_declaration=True)
    sys.exit(1 if so_hong else 0)
