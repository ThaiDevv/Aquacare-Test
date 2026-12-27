#include "portal_web.h"
#include <ArduinoJson.h>
#include <WiFi.h>

namespace aquacare {

namespace {
const IPAddress kApIp(192, 168, 4, 1);
constexpr const char* kPortalUser = "admin";
const IPAddress kApGateway(192, 168, 4, 1);
const IPAddress kApSubnet(255, 255, 255, 0);

// Inline AquaCare wave favicon (100% offline, matches PortalIcon '/farmer' on #22b7ad badge)
static const char kFaviconLink[] PROGMEM =
    "<link rel=\"icon\" type=\"image/svg+xml\" href=\"data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
    "%3Crect width='32' height='32' rx='9' fill='%2322b7ad'/%3E"
    "%3Cpath d='M5 11c2.7 0 2.7-2.6 5.4-2.6s2.7 2.6 5.4 2.6 2.7-2.6 7.2-2.6"
    "M5 16.5c2.7 0 2.7-2.6 5.4-2.6s2.7 2.6 5.4 2.6 2.7-2.6 7.2-2.6"
    "M5 22c2.7 0 2.7-2.6 5.4-2.6s2.7 2.6 5.4 2.6 2.7-2.6 7.2-2.6' "
    "fill='none' stroke='%23082f39' stroke-width='2.1' stroke-linecap='round'/%3E%3C/svg%3E\">";

// Exact AquaCare brand mark SVG (from web/src/components/common/PortalIcon.tsx)
static const char kBrandWaveSvg[] PROGMEM =
    "<svg width=\"22\" height=\"22\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" "
    "stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\" aria-hidden=\"true\">"
    "<path d=\"M2 8c3 0 3-3 6-3s3 3 6 3 3-3 8-3M2 14c3 0 3-3 6-3s3 3 6 3 3-3 8-3M2 20c3 0 3-3 6-3s3 3 6 3 3-3 8-3\"/>"
    "</svg>";

// Shared AquaCare Web Design System CSS (synced 1:1 with web/src/styles/global.css & web/src/features/pond/pond.css)
static const char kAquaCareCss[] PROGMEM = R"rawliteral(
:root{
  font-family:Inter,"Segoe UI",-apple-system,BlinkMacSystemFont,Arial,sans-serif;
  color:#17313b;
  background:#f3f7f9;
  font-synthesis:none;
  text-rendering:optimizeLegibility;
  --bg:#f3f7f9;
  --surface:#ffffff;
  --surface-soft:#eef4f7;
  --surface-tint:#f8fdfc;
  --ink:#17313b;
  --muted:#607680;
  --muted-2:#516977;
  --accent:#087f83;
  --accent-btn:#087478;
  --accent-hover:#065d62;
  --accent-soft:#e3f3f1;
  --brand-mark:#22b7ad;
  --brand-ink:#082f39;
  --sidebar:#102d3b;
  --border:#dce7eb;
  --input-border:#9fbbc1;
  --focus:#23aeb5;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}
*{box-sizing:border-box}
body{margin:0;min-width:0;min-height:100vh;background:var(--bg);color:var(--ink);display:flex;flex-direction:column}
button,a{-webkit-tap-highlight-color:transparent}
button,input,select,textarea{font:inherit}
button{cursor:pointer}
a{color:var(--accent-btn);text-decoration:none}
a:hover{text-decoration:underline}
a:focus-visible,button:focus-visible,input:focus-visible,select:focus-visible,textarea:focus-visible{
  outline:3px solid var(--focus);outline-offset:2px
}

.app-header{
  background:var(--surface);
  border-bottom:1px solid var(--border);
  position:sticky;top:0;z-index:10
}
.header-inner{
  max-width:880px;margin:0 auto;min-height:68px;
  padding:10px 20px;display:flex;align-items:center;justify-content:space-between;gap:14px
}
.brand{display:flex;align-items:center;gap:11px;color:var(--ink);text-decoration:none;min-width:0}
.brand:hover{text-decoration:none}
.brand-symbol{
  display:grid;place-items:center;width:40px;height:40px;flex-shrink:0;
  border-radius:12px;background:var(--brand-mark);color:var(--brand-ink)
}
.brand-text{display:flex;flex-direction:column;gap:2px;min-width:0}
.brand-text strong{font-size:20px;line-height:1.1;letter-spacing:-.5px;color:var(--ink)}
.brand-text small{font-size:9px;font-weight:700;letter-spacing:1.1px;color:var(--muted)}
.header-meta{display:flex;align-items:center;gap:12px;flex-shrink:0}
.breadcrumb{display:flex;gap:8px;align-items:center;color:var(--muted);font-size:13px}
.breadcrumb strong{color:var(--ink);font-weight:600}
.header-avatar{
  display:grid;place-items:center;width:36px;height:36px;flex-shrink:0;
  border-radius:11px;background:#e1eef2;color:#28616c;font-size:12px;font-weight:700
}

.ph-badge{
  display:inline-flex;align-items:center;gap:7px;
  background:#edf3f8;color:#435975;font-size:12px;font-weight:600;
  padding:7px 12px;border-radius:100px;white-space:nowrap
}
.ph-badge::before{content:"";width:7px;height:7px;background:currentColor;border-radius:50%;flex-shrink:0}
.ph-badge.online{background:#ddf8ee;color:#07654a}
.ph-badge.online::before{background:#09976a;box-shadow:0 0 0 3px #0fb38326}
.ph-badge.stale{background:#fff2db;color:#7b4a00}
.ph-badge.stale::before{background:#d97706}
.ph-badge.lost{background:#ffebe7;color:#a0321e}
.ph-badge.lost::before{background:#dc2626}

.main{flex:1;width:100%;max-width:880px;margin:0 auto;padding:24px 20px 32px}
.page-heading{margin-bottom:20px}
.eyebrow{display:inline-block;font-size:10px;font-weight:700;letter-spacing:1.6px;color:var(--accent)}
.page-heading h1{font-size:clamp(24px,3.4vw,32px);margin:8px 0 6px;letter-spacing:-.03em;line-height:1.2}
.page-heading p{margin:0;color:var(--muted);font-size:14px;line-height:1.55}

.hero-card{
  position:relative;isolation:isolate;overflow:hidden;
  border-radius:18px;padding:24px 26px;margin-bottom:20px;color:#fff;
  background:radial-gradient(ellipse at 98% 0%,#25aca2,transparent 62%),linear-gradient(120deg,#103d4c,#087c7f);
  box-shadow:0 10px 24px #103d4c18
}
.hero-content{position:relative;z-index:1;max-width:74%}
.hero-kicker{
  display:inline-flex;align-items:center;gap:8px;
  font-size:10px;letter-spacing:1.4px;color:#c9f3ed;font-weight:700
}
.status-dot{display:inline-block;width:7px;height:7px;background:#46c7a1;border-radius:50%;flex-shrink:0}
.hero-content h2{font-size:clamp(20px,2.8vw,26px);margin:10px 0 6px;letter-spacing:-.5px;line-height:1.25}
.hero-content p{color:#d1ebed;line-height:1.55;font-size:13px;margin:0 0 14px}
.hero-tags{display:flex;flex-wrap:wrap;gap:8px}
.hero-tag{
  display:inline-block;background:#ffffff16;border:1px solid #ffffff35;
  border-radius:7px;padding:5px 10px;font-size:11px;color:#f1fbfb;
  font-family:var(--mono);font-variant-numeric:tabular-nums
}
.hero-art{position:absolute;right:0;top:0;bottom:0;width:44%;color:#80ded5;pointer-events:none}
.hero-art svg{width:100%;height:100%}

.card{
  background:var(--surface);border:1px solid var(--border);
  border-radius:20px;padding:24px;margin-bottom:18px;
  box-shadow:0 12px 36px #1538530a
}
.card-head{
  display:flex;align-items:flex-start;justify-content:space-between;
  flex-wrap:wrap;gap:12px;margin-bottom:18px
}
.card-title{display:flex;align-items:center;gap:12px;min-width:0}
.tile-icon{
  width:40px;height:40px;flex-shrink:0;display:grid;place-items:center;
  border-radius:10px;background:var(--accent-soft);color:var(--accent)
}
.card-title h2{font-size:18px;margin:0;letter-spacing:-.3px;line-height:1.25}
.card-title p{margin:3px 0 0;font-size:13px;color:var(--muted);line-height:1.45}
.badge-group{display:flex;flex-wrap:wrap;gap:8px;align-items:center}

.stat-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.stat-item{
  background:var(--surface-tint);border:1px solid var(--border);
  border-radius:12px;padding:12px 14px;min-width:0
}
.stat-label{font-size:11px;font-weight:700;letter-spacing:.6px;text-transform:uppercase;color:var(--muted);margin-bottom:5px}
.stat-value{
  font-size:13px;font-weight:600;color:var(--ink);
  font-family:var(--mono);font-variant-numeric:tabular-nums;
  word-break:break-word;line-height:1.45
}
.stat-sub{font-size:12px;color:var(--muted-2);margin-top:3px;word-break:break-word}

.section-divider{
  font-size:11px;font-weight:700;letter-spacing:1.2px;text-transform:uppercase;
  color:var(--accent);margin:20px 0 12px;padding-bottom:6px;border-bottom:1px solid var(--border)
}
.section-divider:first-of-type{margin-top:4px}
.form-grid{display:grid;gap:14px}
.row{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.field{min-width:0}
.field label{display:block;font-size:13px;font-weight:600;color:var(--ink);margin-bottom:6px}
.field input,.field select,.field textarea{
  display:block;width:100%;padding:11px 12px;border-radius:8px;
  border:1px solid var(--input-border);background:var(--surface);color:var(--ink);
  font-size:14px;line-height:1.4;transition:border-color .15s,box-shadow .15s
}
.field input:hover,.field select:hover,.field textarea:hover{border-color:#65b7b2}
.field input:focus,.field select:focus,.field textarea:focus{
  border-color:var(--accent);box-shadow:0 0 0 3px #23aeb533;outline:none
}
.field textarea{font-family:var(--mono);font-size:12px;min-height:92px;resize:vertical}
.hint{font-size:12px;color:var(--muted);margin-top:6px;line-height:1.5}
.hint code{
  font-family:var(--mono);font-size:11.5px;background:#eef4f7;
  color:#17313b;padding:1px 5px;border-radius:4px;border:1px solid var(--border)
}
.check-row{
  display:inline-flex;align-items:center;gap:8px;margin-top:8px;
  font-size:13px;color:var(--muted-2);cursor:pointer;user-select:none
}
.check-row input[type="checkbox"]{
  width:16px;height:16px;margin:0;accent-color:var(--accent);cursor:pointer
}

.mode-presets{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}
.mode-presets button{
  background:#edf4f6;color:#254b55;border:1px solid #c5d9dd;
  border-radius:8px;font-size:12px;font-weight:600;padding:7px 11px;
  transition:background .15s,border-color .15s,color .15s
}
.mode-presets button:hover{border-color:#69bab6;background:#e3f3f1}
.mode-presets button[aria-pressed="true"]{
  background:#dcf8ee;border-color:#148578;color:#075c4e
}

.btn-bar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:18px}
.btn{
  display:inline-flex;align-items:center;justify-content:center;gap:8px;
  padding:11px 20px;border-radius:10px;font-size:14px;font-weight:600;
  border:1px solid transparent;text-decoration:none;transition:background .18s,border-color .18s
}
.btn:hover{text-decoration:none}
.btn-pri{background:var(--accent);color:#fff}
.btn-pri:hover{background:var(--accent-hover)}
.btn-warn{background:#fff2db;color:#7b4a00;border-color:#e6c688}
.btn-warn:hover{background:#fde6be}
.btn-dan{background:#dc2626;color:#fff}
.btn-dan:hover{background:#b91c1c}
.btn-soft{background:#edf4f6;color:#254b55;border-color:#c5d9dd}
.btn-soft:hover{background:#e1eef2}

.foundation-note{
  display:flex;align-items:flex-start;gap:12px;padding:15px 16px;margin-top:18px;
  border:1px solid var(--border);border-radius:11px;background:var(--surface-soft)
}
.note-icon{
  display:grid;place-items:center;width:23px;height:23px;flex-shrink:0;
  border:1px solid #70929f;border-radius:50%;font-size:13px;font-weight:700;color:#527684
}
.foundation-note strong{font-size:13px;color:var(--ink)}
.foundation-note p{margin:4px 0 0;font-size:12px;color:var(--muted);line-height:1.6}
.foundation-note code{
  font-family:var(--mono);font-size:11.5px;background:#fff;
  padding:1px 5px;border-radius:4px;border:1px solid var(--border);color:var(--ink)
}

.app-footer{
  display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px;
  max-width:880px;width:100%;margin:0 auto;padding:16px 20px 24px;
  border-top:1px solid var(--border);color:var(--muted);font-size:12px
}

.action-wrap{
  min-height:100vh;display:grid;place-items:center;padding:24px;
  background:radial-gradient(ellipse at top right,#d5efed 0%,transparent 50%),var(--bg)
}
.action-card{
  width:100%;max-width:520px;padding:30px;background:var(--surface);
  border:1px solid var(--border);border-top:4px solid var(--accent);
  border-radius:20px;box-shadow:0 16px 48px #102d3b15;overflow-wrap:anywhere
}
.action-card.warn{border-top-color:#d97706}
.action-card.dan{border-top-color:#dc2626}
.action-icon{
  display:grid;place-items:center;width:48px;height:48px;margin-bottom:18px;
  border-radius:13px;background:#e3f3f1;color:var(--accent);font-size:22px;font-weight:700
}
.action-card.warn .action-icon{background:#fff2db;color:#7b4a00}
.action-card.dan .action-icon{background:#fef2f2;color:#dc2626}
.action-label{font-size:10px;font-weight:700;letter-spacing:1.4px;color:var(--accent)}
.action-card.warn .action-label{color:#b45309}
.action-card.dan .action-label{color:#dc2626}
.action-card h1{margin:10px 0 12px;font-size:24px;line-height:1.25;letter-spacing:-.4px;color:var(--ink)}
.action-card p{margin:0;color:var(--muted);font-size:14px;line-height:1.6}
.action-detail{
  margin:18px 0;padding:14px;border-radius:11px;background:var(--bg);
  border:1px solid var(--border);font-size:13px;color:var(--ink);line-height:1.65
}
.action-kv{display:grid;grid-template-columns:130px 1fr;gap:4px 10px}
.action-kv span{color:var(--muted)}
.action-kv strong{font-family:var(--mono);font-size:12.5px;word-break:break-word}

@media(max-width:680px){
  .breadcrumb{display:none}
  .header-inner{padding:10px 14px;min-height:62px}
  .main{padding:18px 14px 26px}
  .hero-content{max-width:100%}
  .hero-art{opacity:.22;width:62%}
  .hero-card{padding:20px 18px}
  .card{padding:18px 16px;border-radius:16px}
  .stat-grid,.row{grid-template-columns:minmax(0,1fr)}
  .btn-bar .btn{width:100%}
  .action-card{padding:24px 18px}
  .action-kv{grid-template-columns:1fr}
  .app-footer{padding:14px;justify-content:center;text-align:center}
}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
)rawliteral";

}  // namespace

String PortalWeb::htmlEscape(const String& in) {
  String out;
  out.reserve(in.length() + 16);
  for (size_t i = 0; i < in.length(); ++i) {
    char c = in[i];
    switch (c) {
      case '&': out += F("&amp;"); break;
      case '<': out += F("&lt;"); break;
      case '>': out += F("&gt;"); break;
      case '"': out += F("&quot;"); break;
      case '\'': out += F("&#39;"); break;
      default: out += c; break;
    }
  }
  return out;
}

void PortalWeb::sendNoCacheHeaders() {
  server_.sendHeader(F("Cache-Control"), F("no-store, no-cache, must-revalidate, max-age=0"));
  server_.sendHeader(F("Pragma"), F("no-cache"));
  server_.sendHeader(F("Expires"), F("0"));
}

void PortalWeb::begin(const String& apSsid,
                      const String& portalPass,
                      DeviceConfig* cfg,
                      StatusProvider statusFn,
                      ConfigSaveCallback onSave,
                      ActionCallback onReset,
                      ActionCallback onReboot) {
  apSsid_ = apSsid;
  portalPass_ = portalPass;
  cfg_ = cfg;
  statusFn_ = statusFn;
  onSave_ = onSave;
  onReset_ = onReset;
  onReboot_ = onReboot;

  setupRoutes();
}

void PortalWeb::ensureServerStarted() {
  if (!serverStarted_) {
    server_.begin();
    serverStarted_ = true;
  }
}

void PortalWeb::startAp() {
  if (apActive_) return;

  wifi_mode_t cur = WiFi.getMode();
  if (cur == WIFI_STA || cur == WIFI_AP_STA) {
    WiFi.mode(WIFI_AP_STA);
  } else {
    WiFi.mode(WIFI_AP);
  }
  if (!WiFi.softAP(apSsid_.c_str(), portalPass_.c_str())) {
    Serial.println(F("[PORTAL] Không bật được SoftAP."));
    return;
  }
  delay(100);
  WiFi.softAPConfig(kApIp, kApGateway, kApSubnet);

  dns_.setErrorReplyCode(DNSReplyCode::NoError);
  dns_.start(53, "*", kApIp);
  apActive_ = true;
  lastActivityMs_ = millis();
  ensureServerStarted();

  Serial.printf("[PORTAL] SoftAP started: SSID=%s PASS=%s IP=%s (http://%s/)\n",
                apSsid_.c_str(),
                portalPass_.c_str(),
                WiFi.softAPIP().toString().c_str(),
                WiFi.softAPIP().toString().c_str());
}

void PortalWeb::stopAp() {
  if (!apActive_) return;
  dns_.stop();
  WiFi.softAPdisconnect(true);
  if (WiFi.getMode() == WIFI_AP_STA) {
    WiFi.mode(WIFI_STA);
  }
  apActive_ = false;
  Serial.println("[PORTAL] SoftAP stopped.");
}

String PortalWeb::apIp() const {
  return apActive_ ? WiFi.softAPIP().toString() : "";
}

void PortalWeb::poll() {
  if (apActive_) {
    dns_.processNextRequest();
  }
  if (serverStarted_) {
    server_.handleClient();
  }
}

void PortalWeb::setupRoutes() {
  server_.on("/", HTTP_GET, [this]() { handleRoot(); });
  server_.on("/api/status", HTTP_GET, [this]() { handleApiStatus(); });
  server_.on("/save", HTTP_POST, [this]() { handleSave(); });
  server_.on("/reset", HTTP_POST, [this]() { handleReset(); });
  server_.on("/reboot", HTTP_POST, [this]() { handleReboot(); });
  server_.on("/favicon.ico", HTTP_GET, [this]() { server_.send(204); });

  // Captive portal probe endpoints (Android, iOS/macOS, Windows, Firefox)
  server_.on("/generate_204", HTTP_GET, [this]() { handleCaptiveRedirect(); });
  server_.on("/gen_204", HTTP_GET, [this]() { handleCaptiveRedirect(); });
  server_.on("/hotspot-detect.html", HTTP_GET, [this]() { handleCaptiveRedirect(); });
  server_.on("/library/test/success.html", HTTP_GET, [this]() { handleCaptiveRedirect(); });
  server_.on("/ncsi.txt", HTTP_GET, [this]() { handleCaptiveRedirect(); });
  server_.on("/connecttest.txt", HTTP_GET, [this]() { handleCaptiveRedirect(); });
  server_.on("/fwlink", HTTP_GET, [this]() { handleCaptiveRedirect(); });
  server_.on("/redirect", HTTP_GET, [this]() { handleCaptiveRedirect(); });
  server_.on("/canonical.html", HTTP_GET, [this]() { handleCaptiveRedirect(); });
  server_.on("/success.txt", HTTP_GET, [this]() { handleCaptiveRedirect(); });

  server_.onNotFound([this]() { handleNotFound(); });
}

bool PortalWeb::isFromSoftAp() {
  if (!apActive_) return false;
  auto inApSubnet = [](const IPAddress& ip) {
    return ip[0] == kApIp[0] && ip[1] == kApIp[1] && ip[2] == kApIp[2];
  };
  // Mạng nhà trùng dải 192.168.4.x thì không phân biệt được, coi như đến từ LAN
  if (WiFi.status() == WL_CONNECTED && inApSubnet(WiFi.localIP())) return false;
  return inApSubnet(server_.client().remoteIP());
}

// Máy trong SoftAP đã nhập mật khẩu WiFi của bo; máy từ LAN phải đăng nhập bằng cùng mật khẩu đó.
// Dùng Digest để mật khẩu không đi dạng rõ qua HTTP.
bool PortalWeb::authorize() {
  if (!isFromSoftAp() && !server_.authenticate(kPortalUser, portalPass_.c_str())) {
    sendNoCacheHeaders();
    server_.requestAuthentication(DIGEST_AUTH, "AquaCare", F("Sai hoac thieu mat khau trang cai dat."));
    return false;
  }
  lastActivityMs_ = millis();
  return true;
}

void PortalWeb::handleCaptiveRedirect() {
  if (apActive_) {
    server_.sendHeader("Location", String("http://") + WiFi.softAPIP().toString() + "/", true);
    server_.send(302, "text/plain", "Redirecting to AquaCare Setup");
  } else {
    server_.sendHeader("Location", "/", true);
    server_.send(302, "text/plain", "Redirecting to AquaCare Setup");
  }
}

void PortalWeb::handleNotFound() {
  if (apActive_) {
    String host = server_.hostHeader();
    String staIp = (WiFi.status() == WL_CONNECTED) ? WiFi.localIP().toString() : "";
    if (!staIp.isEmpty() && host == staIp) {
      server_.sendHeader("Location", "/", true);
      server_.send(302, "text/plain", "Redirecting to AquaCare Setup");
      return;
    }
    handleCaptiveRedirect();
    return;
  }
  server_.sendHeader("Location", "/", true);
  server_.send(302, "text/plain", "Redirecting to AquaCare Setup");
}

void PortalWeb::handleApiStatus() {
  if (!authorize()) return;
  sendNoCacheHeaders();
  RuntimeStatus st = statusFn_ ? statusFn_() : RuntimeStatus{};
  JsonDocument doc;
  doc["fwVersion"] = FW_VERSION;
  doc["board"] = BOARD_MODEL;
  doc["macColon"] = st.macColon;
  doc["macCompact"] = st.macCompact;
  doc["uptimeSec"] = st.uptimeSec;
  doc["wifiConnected"] = st.wifiConnected;
  doc["wifiSsid"] = cfg_ ? cfg_->wifiSsid : "";
  doc["wifiIp"] = st.wifiIp;
  doc["rssi"] = st.rssi;
  doc["apActive"] = st.apActive;
  doc["apSsid"] = st.apSsid;
  doc["apIp"] = st.apIp;
  doc["webUrl"] = st.wifiConnected
                      ? (String("http://") + st.wifiIp + "/")
                      : (st.apActive ? (String("http://") + st.apIp + "/") : String(""));
  doc["mqttConnected"] = st.mqttConnected;
  doc["mqttLastError"] = st.mqttLastError;
  doc["mqttReturnCode"] = st.mqttReturnCode;
  doc["mqttLastDetail"] = st.mqttLastDetail;
  doc["ntpSynced"] = st.ntpSynced;
  doc["isoTime"] = st.isoTime;
  doc["mode"] = cfg_ ? dataModeToStr(cfg_->dataMode) : "uart";
  doc["tlsMode"] = cfg_ ? tlsModeToStr(cfg_->tlsMode) : "ca";
  doc["mqttHost"] = cfg_ ? cfg_->mqttHost : "";
  doc["mqttPort"] = cfg_ ? cfg_->mqttPort : 0;
  doc["mqttUser"] = (cfg_ && !cfg_->mqttUser.isEmpty()) ? cfg_->mqttUser : st.macCompact;
  doc["telemetryIntervalSec"] = cfg_ ? cfg_->telemetryIntervalSec : DEFAULT_TELEMETRY_INTERVAL_SEC;
  doc["heartbeatIntervalSec"] = cfg_ ? cfg_->heartbeatIntervalSec : DEFAULT_HEARTBEAT_INTERVAL_SEC;
  doc["hasCaCert"] = cfg_ ? !cfg_->caCertPem.isEmpty() : false;
  doc["adcMask"] = cfg_ ? cfg_->adcMask : MASK_ALL;
  doc["nextSeq"] = st.nextSeq;
  doc["offlineBuffered"] = st.offlineBuffered;
  doc["offlineCapacity"] = st.offlineCapacity;
  doc["offlineOverflowed"] = st.offlineOverflowed;
  doc["txTelemetryCount"] = st.txTelemetryCount;
  doc["txHeartbeatCount"] = st.txHeartbeatCount;
  doc["rxCommandCount"] = st.rxCommandCount;
  doc["uartRxFrames"] = st.uart.rxFrames;
  doc["uartRxCrcErrors"] = st.uart.rxCrcErrors;
  doc["uartTxFrames"] = st.uart.txFrames;

  String out;
  serializeJson(doc, out);
  server_.send(200, "application/json; charset=utf-8", out);
}

void PortalWeb::sendActionPage(int httpCode,
                               const char* variant,
                               const char* badgeLabel,
                               const char* title,
                               const String& message,
                               const String& detailHtml,
                               int refreshSec) {
  sendNoCacheHeaders();
  String html;
  html.reserve(6144);
  html += F("<!doctype html><html lang=\"vi\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">");
  if (refreshSec > 0) {
    html += F("<meta http-equiv=\"refresh\" content=\"");
    html += String(refreshSec);
    html += F(";url=/\">");
  }
  html += FPSTR(kFaviconLink);
  html += F("<title>AquaCare · ");
  html += htmlEscape(String(title));
  html += F("</title><style>");
  html += FPSTR(kAquaCareCss);
  html += F("</style></head><body><main class=\"action-wrap\"><section class=\"action-card ");
  html += variant;
  html += F("\"><div class=\"action-icon\" aria-hidden=\"true\">");
  if (strcmp(variant, "dan") == 0) {
    html += F("!");
  } else if (strcmp(variant, "warn") == 0) {
    html += F("&#8635;");
  } else {
    html += FPSTR(kBrandWaveSvg);
  }
  html += F("</div><span class=\"action-label\">");
  html += badgeLabel;
  html += F("</span><h1>");
  html += htmlEscape(String(title));
  html += F("</h1><p>");
  html += htmlEscape(message);
  html += F("</p>");
  if (!detailHtml.isEmpty()) {
    html += F("<div class=\"action-detail\">");
    html += detailHtml;
    html += F("</div>");
  }
  html += F("<div class=\"btn-bar\"><a class=\"btn btn-pri\" href=\"/\">Quay lại trang cấu hình</a>"
            "<a class=\"btn btn-soft\" href=\"/api/status\">Xem /api/status</a></div>"
            "</section></main></body></html>");

  server_.send(httpCode, "text/html; charset=utf-8", html);
}

void PortalWeb::handleRoot() {
  if (!authorize()) return;
  sendNoCacheHeaders();
  RuntimeStatus st = statusFn_ ? statusFn_() : RuntimeStatus{};
  const DeviceConfig& c = *cfg_;

  const bool allOnline = st.wifiConnected && st.mqttConnected;
  const char* headerBadgeClass = allOnline ? "online" : (st.wifiConnected || st.apActive ? "stale" : "lost");
  const char* headerBadgeText = allOnline
                                    ? "Đang trực tuyến"
                                    : (st.wifiConnected ? "Đã nối WiFi · Chờ MQTT"
                                                        : (st.apActive ? "SoftAP Captive Portal" : "Mất kết nối"));

  String html;
  html.reserve(16384);
  html += F("<!doctype html><html lang=\"vi\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta name=\"theme-color\" content=\"#087f83\">");
  html += FPSTR(kFaviconLink);
  html += F("<title>AquaCare · Cấu hình ESP32-S3 IoT</title><style>");
  html += FPSTR(kAquaCareCss);
  html += F("</style></head><body>");

  // Top Header (matches PortalLayout.tsx)
  html += F("<header class=\"app-header\"><div class=\"header-inner\">"
            "<a class=\"brand\" href=\"/\"><span class=\"brand-symbol\">");
  html += FPSTR(kBrandWaveSvg);
  html += F("</span><span class=\"brand-text\"><strong>AquaCare</strong>"
            "<small>AQUACULTURE PLATFORM</small></span></a>"
            "<div class=\"breadcrumb\"><span>Thiết bị IoT</span><span aria-hidden=\"true\">/</span>"
            "<strong>Cấu hình ESP32-S3</strong></div>"
            "<div class=\"header-meta\"><span class=\"ph-badge ");
  html += headerBadgeClass;
  html += F("\">");
  html += headerBadgeText;
  html += F("</span><span class=\"header-avatar\" aria-hidden=\"true\">AC</span></div>"
            "</div></header>");

  html += F("<main class=\"main\">");

  // Page heading (matches PortalPage.tsx / PondPage.tsx)
  html += F("<div class=\"page-heading\">"
            "<span class=\"eyebrow\">THIẾT BỊ IOT · CẤU HÌNH TRỰC TIẾP</span>"
            "<h1>AquaCare ESP32-S3 IoT Node</h1>"
            "<p>Quản lý kết nối WiFi, MQTT TLS và chế độ dữ liệu trên bo mạch "
            "ESP32-S3-N16R8. Hỗ trợ truy cập trực tiếp qua IP LAN và SoftAP Captive Portal.</p>"
            "</div>");

  // Hero summary card (matches PortalPage.tsx .hero-card)
  html += F("<section class=\"hero-card\"><div class=\"hero-content\">"
            "<span class=\"hero-kicker\"><span class=\"status-dot\"></span>AQUACARE / ");
  html += htmlEscape(String(BOARD_MODEL));
  html += F("</span><h2>MAC ");
  html += htmlEscape(st.macColon);
  html += F("</h2><p>");
  if (st.wifiConnected) {
    html += F("Đang kết nối WiFi <strong>");
    html += htmlEscape(c.wifiSsid);
    html += F("</strong> tại <strong>http://");
    html += htmlEscape(st.wifiIp);
    html += F("/</strong> (");
    html += String(st.rssi);
    html += F(" dBm).");
  } else if (st.apActive) {
    html += F("Đang phát SoftAP <strong>");
    html += htmlEscape(st.apSsid);
    html += F("</strong> tại <strong>http://");
    html += htmlEscape(st.apIp);
    html += F("/</strong>.");
  } else {
    html += F("Chưa kết nối WiFi. Giữ nút BOOT &ge; 3 giây để bật SoftAP Captive Portal.");
  }
  html += F("</p><div class=\"hero-tags\">"
            "<span class=\"hero-tag\">FW ");
  html += htmlEscape(String(FW_VERSION));
  html += F("</span><span class=\"hero-tag\">Mode: ");
  html += dataModeToStr(c.dataMode);
  html += F("</span><span class=\"hero-tag\">TLS: ");
  html += tlsModeToStr(c.tlsMode);
  html += F("</span><span class=\"hero-tag\">Uptime: ");
  html += String(static_cast<unsigned long long>(st.uptimeSec));
  html += F("s</span></div></div>"
            "<div class=\"hero-art\" aria-hidden=\"true\">"
            "<svg viewBox=\"0 0 300 200\" fill=\"none\">"
            "<circle cx=\"205\" cy=\"95\" r=\"83\" stroke=\"currentColor\" opacity=\".25\"/>"
            "<circle cx=\"205\" cy=\"95\" r=\"62\" stroke=\"currentColor\" opacity=\".4\"/>"
            "<circle cx=\"205\" cy=\"95\" r=\"42\" stroke=\"currentColor\" opacity=\".6\"/>"
            "<path d=\"M0 132Q50 94 100 132T200 132T300 132M0 162Q50 124 100 162T200 162T300 162\" "
            "stroke=\"currentColor\" opacity=\".32\" stroke-width=\"2\"/></svg></div></section>");

  // Device Status Card
  html += F("<section class=\"card\"><div class=\"card-head\"><div class=\"card-title\">"
            "<span class=\"tile-icon\" aria-hidden=\"true\">"
            "<svg width=\"20\" height=\"20\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" "
            "stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\">"
            "<path d=\"M5 12.55a11 11 0 0 1 14.08 0\"/><path d=\"M8.53 16.11a6 6 0 0 1 6.95 0\"/>"
            "<path d=\"M12 20h.01\"/><path d=\"M1.42 9a16 16 0 0 1 21.16 0\"/></svg></span>"
            "<div><h2>Trạng thái vận hành</h2><p>Thông số thời gian thực từ bo mạch ESP32-S3.</p></div>"
            "</div><div class=\"badge-group\">"
            "<span class=\"ph-badge ");
  html += st.wifiConnected ? "online" : "lost";
  html += F("\">WiFi: ");
  html += st.wifiConnected ? "Đã kết nối" : "Chưa kết nối";
  html += F("</span><span class=\"ph-badge ");
  html += st.mqttConnected ? "online" : "lost";
  html += F("\">MQTT: ");
  html += st.mqttConnected ? "Đã kết nối" : "Ngắt kết nối";
  html += F("</span></div></div><div class=\"stat-grid\">");

  html += F("<div class=\"stat-item\"><div class=\"stat-label\">Định danh thiết bị (MAC)</div>"
            "<div class=\"stat-value\">");
  html += htmlEscape(st.macColon);
  html += F("</div><div class=\"stat-sub\">MQTT topic: ");
  html += htmlEscape(st.macCompact);
  html += F("</div></div>");

  html += F("<div class=\"stat-item\"><div class=\"stat-label\">Mạng WiFi STA (LAN)</div><div class=\"stat-value\">");
  if (st.wifiConnected) {
    html += htmlEscape(st.wifiIp);
    html += F(" (");
    html += String(st.rssi);
    html += F(" dBm)</div><div class=\"stat-sub\">SSID: ");
    html += htmlEscape(c.wifiSsid);
    html += F("</div></div>");
  } else {
    html += F("Chưa kết nối</div><div class=\"stat-sub\">SSID đã lưu: ");
    html += c.wifiSsid.isEmpty() ? String("(chưa đặt)") : htmlEscape(c.wifiSsid);
    html += F("</div></div>");
  }

  html += F("<div class=\"stat-item\"><div class=\"stat-label\">MQTT Broker</div><div class=\"stat-value\">");
  html += htmlEscape(c.mqttHost);
  html += F(":");
  html += String(c.mqttPort);
  html += F("</div><div class=\"stat-sub\">User: ");
  html += htmlEscape(c.mqttUser.isEmpty() ? st.macCompact : c.mqttUser);
  html += F(" · TLS: ");
  html += tlsModeToStr(c.tlsMode);
  if (!st.mqttConnected && !st.mqttLastDetail.isEmpty()) {
    html += F(" · ");
    html += htmlEscape(st.mqttLastDetail);
  }
  html += F("</div></div>");

  html += F("<div class=\"stat-item\"><div class=\"stat-label\">Chế độ dữ liệu &amp; Kênh cảm biến</div>"
            "<div class=\"stat-value\">");
  html += dataModeToStr(c.dataMode);
  html += F(" · adcMask=0x");
  html += String(c.adcMask, HEX);
  html += F("</div><div class=\"stat-sub\">Telemetry: ");
  html += String(c.telemetryIntervalSec);
  html += F("s · Heartbeat: ");
  html += String(c.heartbeatIntervalSec);
  html += F("s</div></div>");

  html += F("<div class=\"stat-item\"><div class=\"stat-label\">SoftAP Captive Portal</div><div class=\"stat-value\">");
  html += st.apActive ? (String("Đang bật · ") + htmlEscape(st.apIp)) : String("Đang tắt (dùng LAN IP)");
  html += F("</div><div class=\"stat-sub\">SSID: ");
  html += htmlEscape(st.apSsid);
  html += F(" · Giữ BOOT &ge; 3s để bật</div></div>");

  html += F("<div class=\"stat-item\"><div class=\"stat-label\">Thống kê truyền nhận</div><div class=\"stat-value\">hb=");
  html += String(st.txHeartbeatCount);
  html += F(" tel=");
  html += String(st.txTelemetryCount);
  html += F(" cmd=");
  html += String(st.rxCommandCount);
  html += F("</div><div class=\"stat-sub\">buf=");
  html += String(st.offlineBuffered);
  html += F("/");
  html += String(st.offlineCapacity);
  html += F(" · uartRx=");
  html += String(st.uart.rxFrames);
  html += F(" · crcErr=");
  html += String(st.uart.rxCrcErrors);
  html += F("</div></div></div></section>");

  // Configuration Form Card (matches PondPage.tsx .pond-form)
  html += F("<form class=\"card\" method=\"POST\" action=\"/save\" "
            "enctype=\"application/x-www-form-urlencoded\" autocomplete=\"off\">"
            "<div class=\"card-head\"><div class=\"card-title\">"
            "<span class=\"tile-icon\" aria-hidden=\"true\">"
            "<svg width=\"20\" height=\"20\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" "
            "stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\">"
            "<circle cx=\"12\" cy=\"12\" r=\"3\"/>"
            "<path d=\"m10 3-1 3-3 1-3 3 2 2-2 2 3 3 3 1 1 3h4l1-3 3-1 3-3-2-2 2-2-3-3-3-1-1-3z\"/></svg></span>"
            "<div><h2>Cấu hình WiFi &amp; MQTT</h2>"
            "<p>Lưu bền vững vào bộ nhớ NVS của ESP32-S3 và áp dụng tự động.</p></div>"
            "</div></div>");

  html += F("<div class=\"section-divider\">1. Kết nối WiFi (2.4 GHz)</div><div class=\"form-grid\">"
            "<div class=\"row\"><div class=\"field\"><label for=\"wifi_ssid\">WiFi SSID</label>"
            "<input id=\"wifi_ssid\" name=\"wifi_ssid\" value=\"");
  html += htmlEscape(c.wifiSsid);
  html += F("\" placeholder=\"Tên mạng WiFi 2.4 GHz\"></div>"
            "<div class=\"field\"><label for=\"wifi_pass\">WiFi Password</label>"
            "<input id=\"wifi_pass\" type=\"password\" name=\"wifi_pass\" autocomplete=\"new-password\" placeholder=\"");
  html += c.wifiPass.isEmpty() ? F("(chưa đặt)") : F("(đã lưu — để trống để giữ nguyên)");
  html += F("\"><label class=\"check-row\">"
            "<input type=\"checkbox\" name=\"clear_wifi_pass\" value=\"1\"> Xóa mật khẩu WiFi (mạng mở)</label>"
            "</div></div></div>");

  html += F("<div class=\"section-divider\">2. Kết nối MQTT Broker &amp; Bảo mật TLS</div><div class=\"form-grid\">"
            "<div class=\"row\"><div class=\"field\"><label for=\"mqtt_host\">MQTT Host / IP</label>"
            "<input id=\"mqtt_host\" name=\"mqtt_host\" value=\"");
  html += htmlEscape(c.mqttHost);
  html += F("\" placeholder=\"192.168.58.26\"></div>"
            "<div class=\"field\"><label for=\"mqtt_port\">MQTT Port</label>"
            "<input id=\"mqtt_port\" type=\"number\" name=\"mqtt_port\" min=\"1\" max=\"65535\" value=\"");
  html += String(c.mqttPort);
  html += F("\"></div></div>"
            "<div class=\"row\"><div class=\"field\"><label for=\"mqtt_user\">MQTT Username</label>"
            "<input id=\"mqtt_user\" name=\"mqtt_user\" value=\"");
  html += htmlEscape(c.mqttUser);
  html += F("\" placeholder=\"Để trống = ");
  html += htmlEscape(st.macCompact);
  html += F("\"></div><div class=\"field\"><label for=\"mqtt_pass\">MQTT Password</label>"
            "<input id=\"mqtt_pass\" type=\"password\" name=\"mqtt_pass\" autocomplete=\"new-password\" placeholder=\"");
  html += c.mqttPass.isEmpty() ? F("(trống)") : F("(đã lưu — để trống để giữ nguyên)");
  html += F("\"></div></div>"
            "<div class=\"hint\">Mỗi bo dùng tài khoản riêng theo MAC: <code>");
  html += htmlEscape(st.macCompact);
  html += F("</code>. Không dùng tài khoản của service.</div></div>");

  html += F("<div class=\"section-divider\">3. Chế độ dữ liệu &amp; Chu kỳ gửi</div><div class=\"form-grid\">"
            "<div class=\"row\"><div class=\"field\"><label for=\"tls_mode\">TLS Mode</label>"
            "<select id=\"tls_mode\" name=\"tls_mode\" autocomplete=\"off\">");
  html += String("<option value=\"ca\"") + (c.tlsMode == TlsMode::VerifyCA ? " selected" : "") +
          ">ca (TLS 8883, kiểm chứng chỉ broker)</option>";
  html += String("<option value=\"insecure\"") + (c.tlsMode == TlsMode::Insecure ? " selected" : "") +
          ">insecure (không an toàn, chỉ để chẩn đoán)</option>";
  html += String("<option value=\"off\"") + (c.tlsMode == TlsMode::Off ? " selected" : "") +
          ">off (Plain TCP 1883)</option>";
  html += F("</select></div>"
            "<div class=\"field\"><label for=\"data_mode\">Chế độ dữ liệu (Data Mode)</label>"
            "<select id=\"data_mode\" name=\"data_mode\" autocomplete=\"off\">");
  html += String("<option value=\"uart\"") + (c.dataMode == DataMode::Uart ? " selected" : "") +
          ">uart (Heartbeat + cầu nối STM32 GPIO17/18)</option>";
  html += String("<option value=\"sim\"") + (c.dataMode == DataMode::Sim ? " selected" : "") +
          ">sim (Heartbeat + telemetry mẫu test E2E)</option>";
  html += F("</select>"
            "<div class=\"mode-presets\" role=\"group\" aria-label=\"Chọn nhanh Data Mode\">"
            "<button type=\"button\" data-mode=\"uart\" aria-pressed=\"");
  html += (c.dataMode == DataMode::Uart ? "true" : "false");
  html += F("\">uart · STM32</button><button type=\"button\" data-mode=\"sim\" aria-pressed=\"");
  html += (c.dataMode == DataMode::Sim ? "true" : "false");
  html += F("\">sim · Test E2E</button></div></div></div>");

  html += F("<div class=\"row\"><div class=\"field\"><label for=\"tel_sec\">Chu kỳ Telemetry sim (giây)</label>"
            "<input id=\"tel_sec\" type=\"number\" name=\"tel_sec\" min=\"1\" max=\"3600\" value=\"");
  html += String(c.telemetryIntervalSec);
  html += F("\"></div><div class=\"field\"><label for=\"hb_sec\">Chu kỳ Heartbeat (15–30 giây)</label>"
            "<input id=\"hb_sec\" type=\"number\" name=\"hb_sec\" min=\"15\" max=\"30\" value=\"");
  html += String(c.heartbeatIntervalSec);
  html += F("\"></div></div>");

  html += F("<div class=\"field\"><label for=\"ca_pem\">CA Certificate PEM (bắt buộc khi TLS = ca)</label>"
            "<textarea id=\"ca_pem\" name=\"ca_pem\" placeholder=\"-----BEGIN CERTIFICATE-----\">");
  html += htmlEscape(c.caCertPem);
  html += F("</textarea><div class=\"hint\">Dán cả dòng BEGIN và END. Thiếu CA thì bo không kết nối MQTT.</div>"
            "</div></div>");

  html += F("<div class=\"btn-bar\"><button class=\"btn btn-pri\" type=\"submit\">Lưu &amp; Áp dụng</button></div></form>");

  // Device Control Card
  html += F("<section class=\"card\"><div class=\"card-head\"><div class=\"card-title\">"
            "<span class=\"tile-icon\" aria-hidden=\"true\">"
            "<svg width=\"20\" height=\"20\" viewBox=\"0 0 24 24\" fill=\"none\" stroke=\"currentColor\" "
            "stroke-width=\"1.8\" stroke-linecap=\"round\" stroke-linejoin=\"round\">"
            "<path d=\"M18.36 6.64a9 9 0 1 1-12.73 0\"/><line x1=\"12\" y1=\"2\" x2=\"12\" y2=\"12\"/></svg></span>"
            "<div><h2>Điều khiển thiết bị</h2>"
            "<p>Khởi động lại bo mạch hoặc xóa toàn bộ cấu hình NVS về mặc định ban đầu.</p></div>"
            "</div></div><div class=\"btn-bar\" style=\"margin-top:0\">"
            "<form method=\"POST\" action=\"/reboot\" style=\"margin:0\">"
            "<button class=\"btn btn-warn\" type=\"submit\">Khởi động lại</button></form>"
            "<form method=\"POST\" action=\"/reset\" style=\"margin:0\" "
            "onsubmit=\"return confirm('Xóa toàn bộ cấu hình NVS và quay về SoftAP mặc định?')\">"
            "<button class=\"btn btn-dan\" type=\"submit\">Reset cấu hình gốc</button></form>"
            "<a class=\"btn btn-soft\" href=\"/api/status\">JSON /api/status</a></div>");

  html += F("<div class=\"foundation-note\"><span class=\"note-icon\" aria-hidden=\"true\">i</span><div>"
            "<strong>Truy cập &amp; Chẩn đoán</strong><p>"
            "Giao diện cấu hình hoạt động đồng thời qua mạng LAN");
  if (st.wifiConnected) {
    html += F(" (<code>http://");
    html += htmlEscape(st.wifiIp);
    html += F("/</code>)");
  }
  html += F(" và SoftAP Captive Portal (<code>http://192.168.4.1/</code> khi giữ nút <code>BOOT</code> &ge; 3 giây). "
            "Serial CLI: 115200 baud (<code>help</code>, <code>status</code>).</p></div></div></section>");

  html += F("</main><footer class=\"app-footer\">"
            "<span>&copy; AquaCare &middot; OOSD</span>"
            "<span>ESP32-S3 IoT Node &middot; ");
  html += htmlEscape(String(FW_VERSION));
  html += F("</span></footer>");

  // Lightweight offline JS: keeps one-tap Data Mode pills synced with <select name="data_mode">
  // (helps mobile/iOS Captive Portal sheets where picker wheels can miss 'Done'; form still works 100% with JS off)
  html += F("<script>(function(){"
            "var s=document.getElementById('data_mode');"
            "if(!s)return;"
            "var b=document.querySelectorAll('.mode-presets button');"
            "function sync(){for(var i=0;i<b.length;i++){b[i].setAttribute('aria-pressed',b[i].getAttribute('data-mode')===s.value?'true':'false');}}"
            "for(var i=0;i<b.length;i++){b[i].addEventListener('click',function(){s.value=this.getAttribute('data-mode');sync();});}"
            "s.addEventListener('change',sync);"
            "})();</script></body></html>");

  server_.send(200, "text/html; charset=utf-8", html);
}

void PortalWeb::handleSave() {
  if (!authorize()) return;
  if (!cfg_) {
    sendActionPage(500,
                   "dan",
                   "AQUACARE / SYSTEM ERROR",
                   "Không thể truy cập cấu hình",
                   "Bộ nhớ cấu hình chưa sẵn sàng trên thiết bị.",
                   "",
                   0);
    return;
  }

  DeviceConfig next = *cfg_;
  if (server_.hasArg("wifi_ssid")) {
    next.wifiSsid = server_.arg("wifi_ssid");
    next.wifiSsid.trim();
  }
  if (server_.hasArg("clear_wifi_pass") && server_.arg("clear_wifi_pass") == "1") {
    next.wifiPass = "";
  } else if (server_.hasArg("wifi_pass") && server_.arg("wifi_pass").length() > 0) {
    next.wifiPass = server_.arg("wifi_pass");
  }

  if (server_.hasArg("mqtt_host")) {
    next.mqttHost = server_.arg("mqtt_host");
    next.mqttHost.trim();
  }
  if (server_.hasArg("mqtt_port")) {
    int p = server_.arg("mqtt_port").toInt();
    if (p >= 1 && p <= 65535) next.mqttPort = static_cast<uint16_t>(p);
  }
  if (server_.hasArg("mqtt_user")) {
    next.mqttUser = server_.arg("mqtt_user");
    next.mqttUser.trim();
  }
  if (server_.hasArg("mqtt_pass") && server_.arg("mqtt_pass").length() > 0) {
    next.mqttPass = server_.arg("mqtt_pass");
  }

  if (server_.hasArg("tls_mode")) {
    TlsMode tm = next.tlsMode;
    if (parseTlsMode(server_.arg("tls_mode"), tm)) {
      next.tlsMode = tm;
    }
  }

  String rawMode;
  if (server_.hasArg("data_mode")) {
    rawMode = server_.arg("data_mode");
  } else if (server_.hasArg("mode")) {
    rawMode = server_.arg("mode");
  }
  if (!rawMode.isEmpty()) {
    DataMode dm = next.dataMode;
    if (parseDataMode(rawMode, dm)) {
      next.dataMode = dm;
    }
  }

  if (server_.hasArg("tel_sec")) {
    int t = server_.arg("tel_sec").toInt();
    if (t >= 1 && t <= 3600) next.telemetryIntervalSec = static_cast<uint16_t>(t);
  }
  if (server_.hasArg("hb_sec")) {
    int h = server_.arg("hb_sec").toInt();
    if (h < MIN_HEARTBEAT_INTERVAL_SEC) h = MIN_HEARTBEAT_INTERVAL_SEC;
    if (h > MAX_HEARTBEAT_INTERVAL_SEC) h = MAX_HEARTBEAT_INTERVAL_SEC;
    next.heartbeatIntervalSec = static_cast<uint16_t>(h);
  }
  if (server_.hasArg("ca_pem")) {
    next.caCertPem = server_.arg("ca_pem");
    next.caCertPem.trim();
  }

  Serial.printf("[PORTAL] POST /save args=%d ssid='%s' mqtt=%s:%u user='%s' tls=%s mode=%s(raw='%s') tel=%u hb=%u\n",
                server_.args(),
                next.wifiSsid.c_str(),
                next.mqttHost.c_str(),
                next.mqttPort,
                next.mqttUser.c_str(),
                tlsModeToStr(next.tlsMode),
                dataModeToStr(next.dataMode),
                rawMode.c_str(),
                next.telemetryIntervalSec,
                next.heartbeatIntervalSec);

  bool saved = onSave_ ? onSave_(next) : false;
  if (saved) {
    String detail;
    detail.reserve(512);
    detail += F("<div class=\"action-kv\">");
    detail += F("<span>WiFi SSID</span><strong>");
    detail += next.wifiSsid.isEmpty() ? String("(chưa đặt)") : htmlEscape(next.wifiSsid);
    detail += F("</strong><span>MQTT Broker</span><strong>");
    detail += htmlEscape(next.mqttHost) + ":" + String(next.mqttPort);
    detail += F("</strong><span>MQTT User</span><strong>");
    detail += next.mqttUser.isEmpty() ? String("(MAC của bo)") : htmlEscape(next.mqttUser);
    detail += F("</strong><span>TLS Mode</span><strong>");
    detail += tlsModeToStr(next.tlsMode);
    detail += F("</strong><span>Data Mode</span><strong>");
    detail += dataModeToStr(next.dataMode);
    detail += F("</strong><span>Chu kỳ</span><strong>tel=");
    detail += String(next.telemetryIntervalSec) + "s / hb=" + String(next.heartbeatIntervalSec) + "s";
    detail += F("</strong></div>");
    const bool missingCa = next.tlsMode == TlsMode::VerifyCA && next.caCertPem.isEmpty();
    if (missingCa) {
      detail += F("<p><strong>Chưa có CA Certificate PEM nên bo sẽ không kết nối MQTT.</strong></p>");
    }

    sendActionPage(200,
                   missingCa ? "warn" : "",
                   "AQUACARE / NVS SAVED",
                   "Đã lưu cấu hình thành công",
                   "Cấu hình mới đã được ghi vào NVS và đang áp dụng.",
                   detail,
                   missingCa ? 0 : 3);
  } else {
    sendActionPage(500,
                   "dan",
                   "AQUACARE / NVS ERROR",
                   "Lưu cấu hình thất bại",
                   "Không thể ghi cấu hình vào phân vùng NVS của ESP32-S3. Vui lòng thử lại hoặc kiểm tra Serial CLI.",
                   "",
                   0);
  }
}

void PortalWeb::handleReset() {
  if (!authorize()) return;
  Serial.println(F("[PORTAL] POST /reset requested."));
  sendActionPage(200,
                 "dan",
                 "AQUACARE / FACTORY RESET",
                 "Đã đặt lại cấu hình gốc",
                 "Toàn bộ cấu hình NVS đã được đưa về mặc định. Thiết bị sẽ mở SoftAP AquaCare-Setup tại 192.168.4.1.",
                 String(F("<div class=\"action-kv\"><span>SoftAP SSID</span><strong>")) + htmlEscape(apSsid_) +
                     F("</strong><span>Địa chỉ cổng</span><strong>http://192.168.4.1/</strong></div>"),
                 4);
  if (onReset_) onReset_();
}

void PortalWeb::handleReboot() {
  if (!authorize()) return;
  Serial.println(F("[PORTAL] POST /reboot requested."));
  sendActionPage(200,
                 "warn",
                 "AQUACARE / REBOOTING",
                 "Đang khởi động lại ESP32-S3",
                 "Bo mạch đang khởi động lại với cấu hình NVS hiện có. Trang sẽ tự động tải lại sau 6 giây.",
                 "",
                 6);
  if (onReboot_) onReboot_();
}

}  // namespace aquacare
