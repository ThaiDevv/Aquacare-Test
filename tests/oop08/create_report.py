"""Create the Word test report from the recorded OOP-08 run."""
from datetime import datetime, timezone
import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / 'docs/testing/oop08'
RUN = BASE / 'RUN-20261216-01'
OUTPUT = BASE / 'REPORT.docx'
summary = json.loads((RUN / 'summary.json').read_text())
build = json.loads((RUN / 'build-results.json').read_text())
assert summary['total'] == 23 and summary['status'] == {'PASSED': 22, 'BLOCKED': 1}

doc = Document()
section = doc.sections[0]
section.page_width, section.page_height = Inches(8.5), Inches(11)
section.top_margin = section.bottom_margin = Inches(1)
section.left_margin = section.right_margin = Inches(1)
section.header_distance = section.footer_distance = Inches(0.35)

for name in ['Normal', 'Title', 'Subtitle', 'Heading 1', 'Heading 2', 'Heading 3', 'Caption', 'Header', 'Footer']:
    style = doc.styles[name]
    style.font.name = 'Times New Roman'
    style.font.color.rgb = RGBColor(0, 0, 0)
    rf = style.element.get_or_add_rPr().get_or_add_rFonts()
    for attr in ['ascii', 'hAnsi', 'eastAsia', 'cs']:
        rf.set(qn('w:' + attr), 'Times New Roman')
    for attr in ['asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme']:
        rf.attrib.pop(qn('w:' + attr), None)
normal = doc.styles['Normal']
normal.font.size = Pt(12)
normal.paragraph_format.line_spacing = 1.1
normal.paragraph_format.space_after = Pt(6)
for name, size in [('Title', 19), ('Heading 1', 15), ('Heading 2', 12.5)]:
    s = doc.styles[name]
    s.font.size = Pt(size)
    s.font.bold = True
    s.paragraph_format.keep_with_next = True
    s.paragraph_format.space_before = Pt(12 if name != 'Title' else 0)
    s.paragraph_format.space_after = Pt(6)
doc.styles['Subtitle'].font.size = Pt(13)
doc.styles['Subtitle'].paragraph_format.space_after = Pt(12)
doc.styles['Caption'].font.size = Pt(10)
doc.styles['Caption'].font.italic = True
doc.styles['Caption'].paragraph_format.space_after = Pt(6)
for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):
    border.set(qn('w:val'), 'nil')

language = OxmlElement('w:lang')
language.set(qn('w:val'), 'vi-VN')
normal.element.get_or_add_rPr().append(language)
props = doc.core_properties
props.title = 'Báo cáo kết quả kiểm thử khung web AquaCare'
props.subject = 'OOP-08, OOP-14; RUN-20261216-01'
props.author = 'AquaCare'
props.keywords = 'AquaCare, OOP-08, OOP-14, kiểm thử frontend'
props.comments = ''
props.version = '1.0'
props.created = props.modified = datetime.now(timezone.utc)

header = section.header.paragraphs[0]
header.text = 'AQUACARE — HỒ SƠ KIỂM THỬ PHẦN MỀM'
header.runs[0].font.size = Pt(9)
header.runs[0].font.color.rgb = RGBColor.from_string('595959')
footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.LEFT
run = footer.add_run('OOP-08 / OOP-14     Phiên bản 1.0')
run.font.size = Pt(9)
tab = OxmlElement('w:ptab')
for key, value in [('alignment', 'right'), ('relativeTo', 'margin'), ('leader', 'none')]:
    tab.set(qn('w:' + key), value)
footer.add_run()._r.append(tab)
footer.add_run('Trang ').font.size = Pt(9)
for code in ['PAGE', 'NUMPAGES']:
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'), code)
    footer._p.append(field)
    if code == 'PAGE':
        footer.add_run(' / ').font.size = Pt(9)


def p(text='', bold=False, size=None, style=None):
    para = doc.add_paragraph(style=style)
    run = para.add_run(text)
    run.bold = bold
    if size:
        run.font.size = Pt(size)
    return para


def h(text, level=1):
    return doc.add_heading(text, level)


def newpage():
    doc.add_page_break()


def table(headers, rows, widths, size=11):
    t = doc.add_table(rows=1, cols=len(headers))
    t.autofit = False
    for column, width in zip(t.columns, widths):
        column.width = Inches(width)
    borders = OxmlElement('w:tblBorders')
    for side in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
        b = OxmlElement('w:' + side)
        for key, value in [('val', 'single'), ('sz', '4'), ('color', 'D9D9D9')]:
            b.set(qn('w:' + key), value)
        borders.append(b)
    t._tbl.tblPr.append(borders)
    for values in [headers] + list(rows):
        row = t.rows[0] if values is headers else t.add_row()
        for cell, text, width in zip(row.cells, values, widths):
            cell.width = Inches(width)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            cp = cell._tc.get_or_add_tcPr()
            margins = OxmlElement('w:tcMar')
            for side, val in [('top', '65'), ('bottom', '65'), ('left', '85'), ('right', '85')]:
                child = OxmlElement('w:' + side)
                child.set(qn('w:w'), val)
                child.set(qn('w:type'), 'dxa')
                margins.append(child)
            cp.append(margins)
            para = cell.paragraphs[0]
            para.paragraph_format.space_after = Pt(0)
            para.paragraph_format.line_spacing = 1.04
            r = para.add_run(str(text))
            r.font.name = 'Times New Roman'
            r.font.size = Pt(size)
            if values is headers:
                r.bold = True
                r.font.color.rgb = RGBColor(0, 0, 0)
        cant = OxmlElement('w:cantSplit')
        row._tr.get_or_add_trPr().append(cant)
    repeat = OxmlElement('w:tblHeader')
    t.rows[0]._tr.get_or_add_trPr().append(repeat)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return t


def link(para, text, target):
    rid = para.part.relate_to(target, RT.HYPERLINK, is_external=True)
    element = OxmlElement('w:hyperlink')
    element.set(qn('r:id'), rid)
    r = OxmlElement('w:r')
    rp = OxmlElement('w:rPr')
    for tag, val in [('color', '000000'), ('u', 'single')]:
        item = OxmlElement('w:' + tag)
        item.set(qn('w:val'), val)
        rp.append(item)
    r.append(rp)
    txt = OxmlElement('w:t')
    txt.text = text
    r.append(txt)
    element.append(r)
    para._p.append(element)


def image(path, width, caption):
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.keep_with_next = True
    para.add_run().add_picture(str(path), width=Inches(width))
    cap = p(caption, style='Caption')
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER


# Page 1: decision and scope, rather than a separate decorative cover.
p('BÁO CÁO KẾT QUẢ KIỂM THỬ', style='Title')
p('Khung web AquaCare', style='Subtitle')
table(['Thông tin hồ sơ', 'Giá trị'], [
    ['Yêu cầu / nhiệm vụ kiểm thử', 'OOP-08 / OOP-14, OOP Sprint 1'],
    ['Đợt kiểm thử', 'RUN-20261216-01, ngày 16/12/2026'],
    ['Phiên bản báo cáo', '1.0, hoàn thành đợt kiểm thử'],
], [2.1, 4.4])
h('Kết luận kiểm thử')
p('Khung web đáp ứng các kiểm tra đã thực thi về khởi động, build, điều hướng, hiển thị ở chiều rộng 400 CSS px, xử lý cấu hình và sinh API client. Trong 23 ca/biến thể, 22 ca đạt và một ca bị chặn do chưa có gateway cùng backend cảnh báo chính thức.')
p('Đã hoàn thành đợt kiểm thử OOP-14 trong phạm vi hiện có. Ca TC-OOP8-06A giữ trạng thái BLOCKED do gateway/backend chưa sẵn sàng. Hồ sơ không yêu cầu bước rà soát.')
table(['Đã lên kế hoạch', 'Đạt', 'Không đạt', 'Bị chặn'], [['23', '22', '0', '1']], [1.75, 1.25, 1.75, 1.75], 11.5)
p('Tỷ lệ đạt trên các ca đã kết luận: 22/(22 + 0) = 100%. Tỷ lệ đã kết luận trên tổng phạm vi: 22/23 = 95,65%. Hai tỷ lệ này chưa phản ánh khả năng hoạt động của backend hoặc mức sẵn sàng triển khai hệ thống.', size=11)
h('Phạm vi đánh giá')
p('Đợt chạy tập trung vào khung frontend React/TypeScript của PR #12: sáu cổng chức năng, route và tải lại trang, menu di động, biến môi trường Kong, client OpenAPI và hàm dựng URL REST/WebSocket.')
p('Đăng nhập, phân quyền, nghiệp vụ backend, kết nối WebSocket thực tế và kiểm thử tải không thuộc phạm vi đã xác minh trong báo cáo này. Kết nối thẻ pH được tách sang OOP-09.')

# Page 2: reproducibility and coverage.
newpage()
h('1. Đối tượng và môi trường kiểm thử')
table(['Thành phần', 'Cấu hình đã ghi nhận'], [
    ['Bản triển khai', 'ngnsusinn/aquacare-oosd, PR #12'],
    ['Commit kiểm thử', summary['sha']],
    ['Hệ điều hành', 'Linux 7.3.8-200.fc44.x86_64, x86_64'],
    ['Công cụ build', 'Node.js 22.23.4; npm 10.9.9; OpenJDK 25.0.5.1'],
    ['Trình duyệt thực thi', 'Orca 1.4.309; viewport 1280 × 900 và giả lập di động 400 × 800 CSS px'],
    ['Địa chỉ frontend', 'http://localhost:5173; biến thể cấu hình chạy riêng tại http://127.0.0.1:5175'],
    ['Gateway được cấu hình', 'VITE_KONG_BASE_URL=http://localhost:8000'],
], [1.6, 4.9], 10.5)
p('Commit được đối chiếu với ref PR và metadata của archive nguồn. Cả 78 file thuộc web/contracts của bản đang chạy đều khớp archive. Các ca đổi schema chạy trên bản sao riêng; sau kiểm tra, mã sản phẩm và cấu hình của website đang mở được giữ nguyên.', size=11)
h('2. Tổng hợp theo nhóm ca')
table(['Mã ca', 'Số lượt', 'Nội dung', 'Kết quả'], [
    ['01', '1', 'Strict, typecheck, build và khởi động', 'Đạt'],
    ['02', '14', 'Redirect; 6 route mở trực tiếp và tải lại; 404', 'Đạt¹'],
    ['03', '1', 'Menu và chiều rộng 400 CSS px', 'Đạt²'],
    ['04', '3', 'Cấu hình trống, sai URL và khôi phục', 'Đạt¹'],
    ['05', '1', 'Sinh client; đổi kiểu dữ liệu; khôi phục', 'Đạt'],
    ['06A', '1', 'REST qua gateway/backend chính thức', 'Bị chặn'],
    ['06B', '1', 'Dựng URL WebSocket từ cấu hình HTTP', 'Đạt'],
    ['06C', '1', 'Dựng URL WebSocket từ cấu hình HTTPS', 'Đạt'],
], [0.65, 0.65, 4.1, 1.1], 10.5)
p('Mã đầy đủ của các ca là TC-OOP8-01 đến TC-OOP8-06C. Ca 02 gồm 14 biến thể; ca 03 gồm bốn phép đo trong cùng một chuỗi thao tác menu.', size=10.5)
p('¹ Kết quả hành vi đạt; ảnh mới chưa thu được do lỗi chụp frame của trình duyệt. Đã lưu DOM và snapshot cấu trúc giao diện. ² Có thêm ảnh đo trước đó trên cùng build; nguồn và thời điểm được nêu tại phụ lục.', size=10.5)

# Page 3: concrete functional observations.
newpage()
h('3. Khởi động, điều hướng và giao diện')
h('3.1. Kiểm tra build', 2)
table(['Thao tác', 'Kết quả'], [
    ['npm ci; npm run gen:api', 'Thành công, mã thoát 0'],
    ['TypeScript strict', 'tsconfig.app.json có strict: true'],
    ['npm run typecheck', 'Mã thoát 0'],
    ['npm run build', 'Mã thoát 0; Vite mở được trang'],
], [3.0, 3.5])
h('3.2. Điều hướng và tải lại', 2)
p('Trang gốc chuyển về /farmer. Sáu cổng dưới đây đều giữ đúng URL và tiêu đề khi mở trực tiếp rồi tải lại. Đường dẫn /qa-not-found hiển thị nội dung “Không tìm thấy trang” cùng mã 404; đây là đánh giá nội dung của ứng dụng SPA.')
table(['Route', 'Tiêu đề cổng', 'Mở trực tiếp / tải lại'], [
    ['/farmer', 'Người nuôi', 'Đúng / Đúng'],
    ['/admin', 'Quản trị', 'Đúng / Đúng'],
    ['/warehouse', 'Kho', 'Đúng / Đúng'],
    ['/installation', 'KTV lắp đặt', 'Đúng / Đúng'],
    ['/maintenance', 'KTV bảo trì', 'Đúng / Đúng'],
    ['/support', 'CSKH', 'Đúng / Đúng'],
], [1.45, 2.55, 2.5])
h('3.3. Menu ở chiều rộng 400 CSS px', 2)
table(['Trang', 'Menu', 'Viewport', 'Chiều rộng trang'], [
    ['/installation', 'Đóng', '400 px', '400 px'],
    ['/installation', 'Mở', '400 px', '400 px'],
    ['/support', 'Đóng', '400 px', '400 px'],
    ['/support', 'Mở', '400 px', '400 px'],
], [1.75, 1.05, 1.5, 2.2])
p('Không ghi nhận tràn ngang trong bốn phép đo. Nút menu mở/đóng đúng trạng thái; chọn CSKH từ menu tại /installation chuyển sang /support và menu tự đóng. Ảnh tại Phụ lục A–B thể hiện số đo và trạng thái menu.')

# Page 4: negative tests and controlled restoration.
newpage()
h('4. Cấu hình và hợp đồng API')
h('4.1. Cấu hình Kong thiếu hoặc không hợp lệ', 2)
table(['Giá trị kiểm tra', 'Kết quả hiển thị'], [
    ['Chuỗi trống', 'Lỗi khởi động ứng dụng. Thông báo: “Thiếu biến môi trường VITE_KONG_BASE_URL.”'],
    ['not-a-url', 'Lỗi khởi động ứng dụng. Thông báo: “VITE_KONG_BASE_URL không phải địa chỉ URL hợp lệ.”'],
    ['Khôi phục http://localhost:8000', 'Trang khởi động bình thường và hiển thị Cổng Người nuôi.'],
], [2.1, 4.4])
p('Mỗi biến thể dùng một tiến trình Vite riêng và được dừng trước khi chuyển biến thể tiếp theo. Thông báo lỗi và trạng thái sau khôi phục đã được lưu trong snapshot JSON.', size=11)
h('4.2. Client sinh tự động bám theo hợp đồng', 2)
p('Thư mục generated/apis có đủ bảy lớp API: AiRag, CommerceOps, FeedingVision, Identity, IotDevice, Notification và PondConfig. Ca đối chứng dùng một file TypeScript gán chuỗi “Ao QA” cho trường PondCreate.pondName.')
table(['Giai đoạn', 'Thực hiện', 'Kết quả build'], [
    ['Đối chứng ban đầu', 'pondName giữ kiểu string', 'Thành công, exit 0'],
    ['Thay đổi hợp đồng', 'Chỉ đổi PondCreate.pondName sang integer, sinh lại client', 'TS2322, exit 2'],
    ['Khôi phục', 'Trả schema về string, sinh lại client; giữ file thử để build', 'Thành công, exit 0'],
], [1.25, 3.65, 1.6])
p('Lỗi được ghi nhận đúng tại src/qa-oop14-typecheck.ts(2,14): “Type \'string\' is not assignable to type \'number\'.” Đây là kết quả mong đợi của ca thử, không phải lỗi sản phẩm.', size=11)
p('Sau khôi phục, nội dung schema và hash của toàn bộ mã sinh trùng mốc đối chứng; file thử đã được xóa. Kết quả này chỉ xác minh phần client contract của NFR-MAINT-002 / TC-NFR-15, chưa xác minh hợp đồng của các backend.')
h('4.3. Dựng URL WebSocket', 2)
table(['Cấu hình Kong', 'URL thực tế trả về'], [
    ['http://localhost:8000', 'ws://localhost:8000/ws/v1/ponds/qa-pond/live'],
    ['https://kong.example.test', 'wss://kong.example.test/ws/v1/ponds/qa-pond/live'],
], [2.15, 4.35], 10.5)
p('Cả hai URL khớp kỳ vọng. Miền .test chỉ dùng để kiểm tra hàm dựng URL; chưa có phép thử thiết lập kết nối WebSocket đến miền này.', size=11)

# Page 5: distinguish observations in the two environments.
newpage()
h('5. REST qua gateway')
h('5.1. Kết quả của lượt tự động', 2)
p('Client gửi GET đến http://localhost:8000/api/v1/alerts, đúng host và path cấu hình. Tại lượt tự động, không có gateway chính thức đang lắng nghe: trình duyệt nhận FetchError, curl kết thúc với mã 7 và không có HTTP response. Vì chưa triển khai gateway/backend, ca TC-OOP8-06A được giữ ở trạng thái BLOCKED.')
h('5.2. Bằng chứng bổ sung từ Kong QA local', 2)
p('Trước lượt tự động, môi trường Kong QA bổ sung đã nhận request từ API client. Ảnh Network và log do người kiểm thử cung cấp khớp thời điểm cùng Request ID. Upstream, tức backend đích mà Kong chuyển tiếp đến, chưa có target trong cấu hình QA nên phản hồi là HTTP 503.')
table(['Trường đối chiếu', 'Giá trị đã quan sát'], [
    ['URL và method', 'GET http://localhost:8000/api/v1/alerts'],
    ['Status / gateway', '503 Service Temporarily Unavailable; kong/3.8.0'],
    ['Thời điểm phản hồi', '16/12/2026 22:47:18, UTC+7 (15:47:18 UTC)'],
    ['Origin / Referer', 'http://localhost:5173 / http://localhost:5173/'],
    ['X-Correlation-ID', '5e1a43ae-c720-4542-9fec-99b91fda0da7'],
    ['X-Kong-Request-ID', 'c81a05497987723c170cdc0ae9166544'],
], [1.6, 4.9], 10.5)
image(RUN / 'prior-evidence/rest-client-console.png', 6.4,
      'Hình 1. Lời gọi getAlerts() qua client sinh tự động và phản hồi HTTP 503. Ảnh do người kiểm thử cung cấp.')
p('Bằng chứng này xác nhận tuyến frontend → Kong QA local. Nó chưa xác nhận cấu hình gateway chính thức, dữ liệu cảnh báo hoặc nghiệp vụ backend. Request ID trong Network khớp access log lưu trong hồ sơ; Correlation ID được lấy từ response header. Ảnh đối chiếu tại Phụ lục C.', size=11)

# Page 6: evidence register and closure criteria.
newpage()
h('6. Hồ sơ bằng chứng và việc còn mở')
p('Mỗi dòng CSV có mã thực thi riêng, commit, dữ liệu kiểm tra, thời điểm, kết quả thực tế và đường dẫn bằng chứng. File dùng UTF-8 BOM, dấu phẩy và CRLF. Đã kiểm tra đường dẫn, tính duy nhất của 23 Execution ID và hash các tệp bằng chứng.')
table(['Hồ sơ', 'Nội dung để đối chiếu'], [
    ['test-results.csv', '23 bản ghi thực thi; không áp dụng bước rà soát'],
    ['build-results.json và log build', 'Mã thoát; 7 lớp API; kiểm tra khôi phục schema/generated'],
    ['browser-results.json', 'URL, tiêu đề, thông báo lỗi, số đo và trạng thái menu'],
    ['browser-events.jsonl', 'Chuỗi thao tác trình duyệt cùng thời điểm thực thi'],
    ['06a-rest-observation.json', 'Request REST từ client trong lượt tự động'],
    ['prior-evidence/', 'Ảnh responsive, ảnh Network và log Kong có trước lượt tự động'],
    ['SHA256SUMS.json', 'Hash kiểm tra tính toàn vẹn tệp trong đợt chạy'],
], [2.25, 4.25], 10.5)
para = p('Bộ hồ sơ gốc: ', size=11)
link(para, 'CSV thực thi', 'RUN-20261216-01/test-results.csv')
para.add_run('; ')
link(para, 'gói bằng chứng', 'OOP14-evidence.zip')
para.add_run('. Các liên kết dùng khi báo cáo được giữ cùng thư mục hồ sơ.')
h('6.1. Giới hạn bằng chứng', 2)
p('Orca đọc được trang và nhận thao tác nhưng chức năng chụp ảnh mới báo timeout do trang không vẽ frame. Vì vậy, ca 02 và 04 hiện có bằng chứng DOM/snapshot, chưa có đủ ảnh theo kế hoạch. Các ảnh responsive tại phụ lục được chụp trước đó trên cùng build; thời điểm gốc được giữ nguyên.')
h('6.2. Hoàn thành đợt kiểm thử', 2)
p('Đợt kiểm thử hiện tại đã hoàn thành với 22 PASSED, 0 FAILED và 1 BLOCKED do phụ thuộc gateway/backend. Kết quả BLOCKED của ca TC-OOP8-06A được giữ nguyên trong CSV và báo cáo.')
p('Chưa ghi nhận ca FAILED sản phẩm trong phạm vi đã thực thi nên chưa phát sinh Bug hoặc bản ghi retest. Workflow build/contract đã được soạn nhưng chưa chạy trên GitHub; chưa có URL job CI. Kết quả local không thay thế bằng chứng CI.')
p('Căn cứ: Hướng dẫn thực thi OOP-08, trang 01–06; CSV và bằng chứng của RUN-20261216-01. Báo cáo chốt phạm vi kiểm thử hiện tại. Kết quả này chưa xác nhận hệ thống sẵn sàng triển khai.', size=10.5)


def paired_evidence(route, title, first_caption, second_caption, paragraph):
    newpage()
    h(title)
    p(paragraph, size=11)
    t = doc.add_table(rows=1, cols=2)
    t.autofit = False
    for col in t.columns:
        col.width = Inches(3.25)
    for cell, state, caption in zip(t.rows[0].cells, ['closed', 'open'], [first_caption, second_caption]):
        cell.width = Inches(3.25)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
        para = cell.paragraphs[0]
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        para.paragraph_format.keep_with_next = True
        para.add_run().add_picture(str(RUN / f'prior-evidence/{route}-menu-{state}.png'), width=Inches(2.95))
        cap = cell.add_paragraph(caption, style='Caption')
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p('Giá trị đọc trực tiếp từ DOM: viewport = 400 px, page = 400 px. Nhãn QA trên ảnh là phần chú thích tạm thời, được gỡ sau khi chụp; không phải giao diện DevTools.', size=10.5)


paired_evidence('installation', 'Phụ lục A. Cổng KTV lắp đặt ở 400 px',
                'Hình 2. Menu đóng, 22:20:23 UTC+7.', 'Hình 3. Menu mở, 22:20:21 UTC+7.',
                'Ảnh chụp ngày 16/12/2026, trước lượt tự động. Cả trạng thái đóng và mở menu đều có chiều rộng trang bằng chiều rộng viewport.')
paired_evidence('support', 'Phụ lục B. Cổng CSKH ở 400 px',
                'Hình 4. Menu đóng, 22:20:24 UTC+7.', 'Hình 5. Menu mở, 22:20:26 UTC+7.',
                'Sau khi chọn CSKH từ menu cổng KTV lắp đặt, URL chuyển sang /support và menu tự đóng. Ảnh ngày 16/12/2026 ghi nhận cả hai trạng thái menu.')

newpage()
h('Phụ lục C. Request REST đến Kong QA')
p('Ảnh Network do người kiểm thử cung cấp. Response Date là 15:47:18 UTC ngày 16/12/2026; Request ID khớp dòng GET /api/v1/alerts trả 503 trong access log đã lưu.', size=11)
image(RUN / 'prior-evidence/rest-general.png', 5.15,
      'Hình 6. URL, method, status, gateway và mã truy vết của request REST. Đây là bằng chứng của Kong QA bổ sung.')
p('Access log lúc 15:47:18 UTC: GET /api/v1/alerts, status 503, Referer http://localhost:5173/, kong_request_id c81a05497987723c170cdc0ae9166544. Nguồn: kong-user-supplied.log trong prior-evidence/.', size=10)

doc.save(OUTPUT)
print(OUTPUT)
