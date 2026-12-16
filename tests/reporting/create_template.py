"""Build the team's editable Word template for task test reports."""
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[2]
doc = Document()
s = doc.sections[0]
s.page_width, s.page_height = Inches(8.5), Inches(11)
s.top_margin = s.bottom_margin = s.left_margin = s.right_margin = Inches(1)
s.header_distance = s.footer_distance = Inches(.35)
for name in ['Normal', 'Title', 'Subtitle', 'Heading 1', 'Heading 2', 'Caption', 'Header', 'Footer']:
    style = doc.styles[name]
    style.font.name = 'Times New Roman'
    style.font.color.rgb = RGBColor(0, 0, 0)
    rf = style.element.get_or_add_rPr().get_or_add_rFonts()
    for key in ['ascii', 'hAnsi', 'eastAsia', 'cs']:
        rf.set(qn('w:' + key), 'Times New Roman')
    for key in ['asciiTheme', 'hAnsiTheme', 'eastAsiaTheme', 'cstheme']:
        rf.attrib.pop(qn('w:' + key), None)
doc.styles['Normal'].font.size = Pt(12)
doc.styles['Normal'].paragraph_format.line_spacing = 1.1
doc.styles['Normal'].paragraph_format.space_after = Pt(6)
for name, size in [('Title', 18), ('Heading 1', 15), ('Heading 2', 12.5)]:
    style = doc.styles[name]
    style.font.size = Pt(size)
    style.font.bold = True
    style.paragraph_format.keep_with_next = True
    style.paragraph_format.space_before = Pt(12 if name != 'Title' else 0)
    style.paragraph_format.space_after = Pt(6)
for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):
    border.set(qn('w:val'), 'nil')
doc.core_properties.title = 'Mẫu báo cáo kết quả kiểm thử theo task'
doc.core_properties.author = 'AquaCare'
doc.core_properties.subject = 'Biểu mẫu dùng chung; thay các trường trong ngoặc vuông trước bàn giao'
doc.core_properties.comments = ''
header = s.header.paragraphs[0]
header.add_run('AQUACARE — BÁO CÁO KIỂM THỬ THEO TASK').font.size = Pt(9)
footer = s.footer.paragraphs[0]
footer.add_run('[Mã task]     [Phiên bản]     Trang ').font.size = Pt(9)
for code in ['PAGE', 'NUMPAGES']:
    field = OxmlElement('w:fldSimple')
    field.set(qn('w:instr'), code)
    footer._p.append(field)
    if code == 'PAGE':
        footer.add_run(' / ').font.size = Pt(9)


def p(text, size=12):
    para = doc.add_paragraph()
    para.add_run(text).font.size = Pt(size)
    return para


def h(text):
    doc.add_heading(text, 1)


def table(head, rows, widths):
    t = doc.add_table(rows=1, cols=len(head))
    t.autofit = False
    for c, width in zip(t.columns, widths):
        c.width = Inches(width)
    edges = OxmlElement('w:tblBorders')
    for side in ['top', 'bottom', 'left', 'right', 'insideH', 'insideV']:
        edge = OxmlElement('w:' + side)
        for key, value in [('val', 'single'), ('sz', '4'), ('color', 'D9D9D9')]:
            edge.set(qn('w:' + key), value)
        edges.append(edge)
    t._tbl.tblPr.append(edges)
    for i, texts in enumerate([head] + rows):
        row = t.rows[0] if i == 0 else t.add_row()
        row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
        for cell, text, width in zip(row.cells, texts, widths):
            cell.width = Inches(width)
            para = cell.paragraphs[0]
            para.paragraph_format.space_after = Pt(4)
            para.paragraph_format.space_before = Pt(4)
            r = para.add_run(text)
            r.font.size = Pt(11)
            r.font.name = 'Times New Roman'
            if i == 0:
                r.bold = True
                r.font.color.rgb = RGBColor(0, 0, 0)
    t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
    return t


doc.add_paragraph('BÁO CÁO KẾT QUẢ KIỂM THỬ', 'Title')
p('[Tên tính năng hoặc hạng mục được kiểm thử]')
table(['Kiểm soát tài liệu', 'Thông tin'], [
    ['Mã tài liệu / task', '[Mã báo cáo] / [Task tính năng] / [Task kiểm thử]'],
    ['Phiên bản / ngày lập', '[Phiên bản] / [Ngày, múi giờ]'],
    ['Đợt kiểm thử / sprint', '[Test_Run_ID] / [Sprint]'],
    ['Người lập / người thực hiện', '[Họ tên, vai trò; công cụ tự động nếu có]'],
    ['Người rà soát / trạng thái', '[Chưa phân công hoặc họ tên] / [PENDING, APPROVED hoặc CHANGES_REQUESTED]'],
], [2.1, 4.4])
h('1. Kết luận kiểm thử')
p('[Nêu kết quả chính, sai lệch đáng chú ý và quyết định đề xuất: đủ điều kiện chốt, chốt có điều kiện hoặc chưa đủ điều kiện. Mọi kết luận phải dựa trên ca đã chạy và bằng chứng đã lưu.]')
table(['Tổng số', 'PASSED', 'FAILED', 'BLOCKED', 'SKIPPED', 'NOT_RUN'], [
    ['[N]', '[N]', '[N]', '[N]', '[N]', '[N]'],
], [1.1, 1.1, 1.0, 1.1, 1.1, 1.1])
p('[Tỷ lệ đạt = PASSED/(PASSED + FAILED). Tỷ lệ đã kết luận = (PASSED + FAILED)/tổng ca-biến thể. Dùng N/A nếu mẫu số bằng 0. Giải thích phần bị chặn và giới hạn bằng chứng.]', 10.5)
h('2. Phạm vi và căn cứ')
p('[Mô tả phạm vi đã kiểm tra; phần ngoài phạm vi; yêu cầu và tiêu chí nghiệm thu được dùng. Ghi mã task, tài liệu/phiên bản hoặc liên kết nguồn.]')
p('[Lịch sử sửa đổi: phiên bản, ngày, người sửa và nội dung thay đổi. Giữ dấu vết khi cập nhật kết luận sau retest.]', 10.5)

doc.add_page_break()
h('3. Build, môi trường và phương pháp')
table(['Thành phần', 'Cấu hình thực tế'], [
    ['Build / commit', '[SHA đầy đủ hoặc mã build bất biến; PR/tag nếu có]'],
    ['Môi trường / dữ liệu', '[LOCAL/QA/...; dữ liệu và phiên bản]'],
    ['Nền tảng / công cụ', '[OS, trình duyệt, phiên bản, thiết bị hoặc viewport]'],
    ['Phụ thuộc / cấu hình', '[URL, service, điều kiện kết nối; không ghi bí mật]'],
    ['Thời gian / thực hiện', '[Bắt đầu, kết thúc, múi giờ; thủ công/tự động/kết hợp]'],
], [2.0, 4.5])
p('[Mô tả ngắn phương pháp, lệnh hoặc kịch bản đã thực thi; cách kiểm soát dữ liệu; cách khôi phục sau các ca kiểm thử âm.]')
h('4. Kết quả theo ca kiểm thử')
table(['Mã ca / yêu cầu', 'Dữ liệu và kỳ vọng', 'Kết quả thực tế', 'Trạng thái / bằng chứng'], [
    ['[TC-… / FR-…]', '[Biến thể; tiêu chí đo được]', '[Giá trị hoặc thông báo đã quan sát]', '[Trạng thái; mã bằng chứng]'],
    ['[TC-… / NFR-…]', '[Ngưỡng, đơn vị và điều kiện]', '[Số đo và điều kiện thực tế]', '[Trạng thái; mã bằng chứng]'],
], [1.2, 1.75, 1.8, 1.75])
p('[Thêm dòng theo phạm vi task. Ghi riêng từng biến thể cần kết luận độc lập; đối chiếu số tổng với CSV. Không đánh dấu PASSED cho bước chưa thực thi hoặc suy ra kết quả backend từ phản hồi mock.]', 10.5)
h('5. Lỗi, phụ thuộc và kiểm thử lại')
table(['Mã / loại', 'Ảnh hưởng và bằng chứng', 'Xử lý / kết quả retest'], [
    ['[Bug hoặc BLOCKED]', '[Tái hiện, ảnh hưởng, nguyên nhân đã xác minh; phần chưa biết] ', '[Điều kiện chạy lại; Execution_ID mới; liên kết lượt cũ]'],
], [1.2, 2.75, 2.55])
p('[Nếu không phát hiện lỗi, ghi rõ phạm vi đã chạy. Không tạo mã Bug hoặc kết quả retest giả. Phân biệt lỗi sản phẩm với thiếu môi trường và lỗi của công cụ kiểm thử.]', 10.5)

doc.add_page_break()
h('6. Bằng chứng và khả năng truy vết')
table(['Mã bằng chứng', 'Tệp / nguồn / thời điểm', 'Nội dung xác nhận'], [
    ['[EV-01]', '[Ảnh, log, video hoặc job CI; đường dẫn tương đối; thời điểm] ', '[Ca nào, số đo hoặc hành vi nào]'],
    ['[EV-02]', '[Nguồn người thực hiện/công cụ; build tương ứng]', '[Giới hạn hoặc phần cần đối chiếu]'],
], [1.1, 2.8, 2.6])
p('[Đặt ảnh ngay dưới đoạn phân tích liên quan hoặc trong phụ lục. Mỗi ảnh có số hình, chú thích, nguồn và thời điểm. Phân biệt ảnh của lần chạy hiện tại với bằng chứng tái sử dụng. Che token, cookie và dữ liệu riêng.]', 10.5)
h('7. Điều kiện chốt và bàn giao')
p('[Đối chiếu tiêu chí hoàn tất của task. Nêu phần đạt, phần còn mở, điều kiện cần để tiếp tục và trách nhiệm đã thống nhất. Chỉ ghi người phụ trách hoặc hạn xử lý khi đã được xác nhận.]')
p('[Liên kết CSV, thư mục bằng chứng, CI, Bug và task bàn giao. Nếu chưa có CI hoặc phê duyệt, ghi trạng thái thực tế thay vì để người đọc suy đoán.]')
table(['Mục rà soát', 'Thông tin ghi nhận'], [
    ['Đề xuất của người lập', '[Chốt / chốt có điều kiện / chưa chốt; lý do]'],
    ['Kết quả rà soát', '[PENDING / APPROVED / CHANGES_REQUESTED]'],
    ['Người rà soát / thời điểm', '[Chưa rà soát hoặc họ tên, thời điểm thực tế]'],
    ['Ý kiến / điều kiện còn mở', '[Ý kiến thực tế; không tự điền phê duyệt]'],
], [2.1, 4.4])
h('Phụ lục và tài liệu tham chiếu')
p('[Kế hoạch kiểm thử, yêu cầu, release note, tài liệu hợp đồng và nguồn bằng chứng. Thêm phụ lục khi cần; không tăng số trang chỉ để lặp lại CSV.]')
p('Hướng dẫn dùng mẫu: thay toàn bộ trường trong ngoặc vuông, cập nhật header/footer, xóa hướng dẫn không còn cần thiết và kiểm tra từng trang trước khi bàn giao. Lưu báo cáo riêng của task với tên REPORT.docx.', 10.5)

target = ROOT / 'docs/testing/templates/TEST-REPORT-TEMPLATE.docx'
target.parent.mkdir(parents=True, exist_ok=True)
doc.save(target)
print(target)
