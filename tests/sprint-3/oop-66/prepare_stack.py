import json, pathlib, subprocess, os

p = pathlib.Path
out = p(os.environ["OOP66_HOME"])
out.mkdir(parents=True, exist_ok=True)
d = json.loads(
    subprocess.check_output(
        "docker compose -p oop66 --profile local-db config --format json".split(),
        cwd=os.environ["OOP66_ROOT"],
    )
)
assert (
    d["services"]["svc-iot-device"]["environment"].get("DB_HOST", "postgres")
    == "postgres"
)
names = "api-gateway event-bus postgres mqtt-broker svc-identity svc-iot-device svc-pond-config svc-notification".split()
for name in list(d["services"]):
    if name not in names:
        del d["services"][name]
        continue
    s = d["services"][name]
    s["container_name"] = "oop66-" + name
    if "build" in s:
        s["image"] = "oop66-" + name + ":d9aa23f"
    s.pop("ports", None)
    if name == "api-gateway":
        s["ports"] = ["127.0.0.1:18660:8000"]
    if name == "mqtt-broker":
        s["ports"] = ["127.0.0.1:11666:1883"]
for name, s in d["networks"].items():
    s["name"] = "oop66-" + name
for name, s in d["volumes"].items():
    s["name"] = "oop66-" + name
(out / "compose.json").write_text(json.dumps(d), encoding="utf-8")
