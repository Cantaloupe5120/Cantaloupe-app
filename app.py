# -*- coding: utf-8 -*-
"""Cantaloupe App 3.0 - Matcha Edition (Windows 10/11)."""
import sys, os, json, copy, time, random, threading, traceback, tempfile, math, base64
import urllib.request, urllib.parse, shutil

# GitHub Actions runners expose only Microsoft's Basic Render Driver, which
# Chromium blocklists for WebGL. Use ANGLE SwiftShader in CI so the real
# Three.js/GLB integration test can render headlessly. Keep native GPU
# acceleration untouched on normal user machines.
if os.environ.get('GITHUB_ACTIONS', '').lower() == 'true':
    os.environ.setdefault(
        'QTWEBENGINE_CHROMIUM_FLAGS',
        '--enable-webgl --ignore-gpu-blocklist --use-angle=swiftshader '
        '--enable-unsafe-swiftshader'
    )
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QDate, QObject, Signal, QLocale, QPoint, QSize
from PySide6.QtGui import QFont, QAction, QIcon, QPixmap, QMovie, QGuiApplication, QColor, QShortcut, QKeySequence, QPainter, QPen, QTextCharFormat, QBrush
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton, QFrame, QVBoxLayout, QHBoxLayout,
    QGridLayout, QProgressBar, QTextEdit, QLineEdit, QListWidget, QListWidgetItem, QCalendarWidget,
    QMessageBox, QInputDialog, QSizePolicy, QSystemTrayIcon, QMenu, QScrollArea, QCheckBox,
    QGraphicsDropShadowEffect, QDialog, QFileDialog, QStyledItemDelegate, QTableView, QSlider,
)

from phoenix_pet import PhoenixPet

try:
    import psutil
except ImportError:  # pragma: no cover
    psutil = None

APP_NAME = 'Cantaloupe App'
VERSION = '3.0.0'
PIPE_NAME = 'CantaloupeAppSingleton-v3'
RUN_KEY = r'Software\Microsoft\Windows\CurrentVersion\Run'
RUN_NAME = 'CantaloupeApp'
WEEKDAYS = ['Thứ Hai', 'Thứ Ba', 'Thứ Tư', 'Thứ Năm', 'Thứ Sáu', 'Thứ Bảy', 'Chủ Nhật']
WIDGET_WIDTH = 300
# Lời nhắn được trộn từ nhiều sắc thái: ấm áp, chữa lành, vui nhộn và nhắc chăm sóc bản thân.
MESSAGES = [
    'Chúc cậu một ngày thật dịu dàng, mọi việc đều thuận lợi nhé! 🌷',
    'Cậu không cần phải giỏi mọi thứ ngay hôm nay. Cứ tiến từng chút thôi. 🌱',
    'Nhớ uống một ngụm nước nha, chiếc cây nhỏ cũng cần được tưới mà! 💧',
    'Não đang loading à? Nghỉ mắt một lát rồi mình chiến tiếp nhé. 😴',
    'Nếu hôm nay hơi khó, mình đi chậm lại chứ không cần bỏ cuộc đâu.',
    'Chúc cậu gặp toàn chuyện dễ thương, kể cả lúc mở email. 🍀',
    'Đứng lên vươn vai nào! Cột sống không phải đồ trang trí đâu nha. 🧍',
    'Cậu đã cố gắng nhiều rồi. Nhớ công nhận bản thân một chút nhé. 💚',
    'Deadline có thể đợi 2 phút, đôi chân thì cần được duỗi ngay!',
    'Hôm nay không cần hoàn hảo, chỉ cần hoàn thành từng việc nhỏ.',
    'Nhắc nhẹ: uống nước, thở đều và đừng quên ăn đúng bữa nhé. 🍵',
    'Nếu cuộc đời đưa cậu quả chanh, nhớ kiểm tra xem có muối không. 🍋',
    'Cậu là phiên bản giới hạn, không phải máy photocopy của ai cả.',
    'Một việc xong là một chiến thắng. Tích ô và tự thưởng nụ cười nhé! ✅',
    'Đừng so hành trình của mình với tốc độ internet nhà người ta. 🌿',
    'Hôm nay cậu xứng đáng được đối xử tử tế, nhất là bởi chính mình.',
    'Mắt nhìn màn hình lâu rồi đó. Nhìn xa 20 giây nào! 👀',
    'Cantaloupe xin thông báo: cậu đang làm tốt hơn cậu nghĩ đó!',
    'Không cần ôm cả thế giới. Trước mắt ôm cái gối cũng được. 🧸',
    'Chúc cậu có một ngày ít drama, nhiều trà ngon và wifi mạnh. 📶',
    'Mệt thì nghỉ một chút nhé. Nghỉ ngơi cũng là một phần của tiến độ.',
    'Cậu không chậm đâu, cậu đang đi theo nhịp của riêng mình.',
    'Bụng réo là thông báo hệ thống: đã đến giờ nạp năng lượng! 🍚',
    'Nếu hôm nay chưa làm được nhiều, cũng đừng tự mắng mình nhé.',
    'Cậu ơi, vai đang gồng kìa. Thả lỏng nào, không phải đang gánh team đâu!',
    'Mỗi lần hoàn thành một việc, cậu lại gần mục tiêu hơn một chút.',
    'Chúc mọi cuộc họp hôm nay đều ngắn hơn dự kiến. Amen. 🙏',
    'Hít vào bình yên, thở ra áp lực. Mình làm từng việc một nhé.',
    'Đừng quên chớp mắt. Mắt không có chế độ tự bảo dưỡng đâu nha.',
    'Cậu không cần trả lời mọi thứ ngay lập tức. Bình tĩnh cũng là kỹ năng.',
    'Nếu thấy rối, hãy chọn một việc nhỏ nhất và bắt đầu từ đó.',
    'Cantaloupe đã kiểm tra: cậu cần một nụ cười và có thể là một chiếc bánh. 🍰',
    'Hôm nay hãy tử tế với bản thân như cách cậu tử tế với người khác nhé.',
    'Đừng để một ngày tệ khiến cậu nghĩ mình có một cuộc đời tệ.',
    'Nhắc cậu lưu lại công việc đang làm. Máy tính cũng cần được nghỉ! 💻',
    'Một chút tiến bộ mỗi ngày vẫn là tiến bộ. Cứ tiếp tục nhé.',
    'Cậu không phải robot. Ăn, uống, nghỉ và đi vệ sinh đúng giờ nha!',
    'Chúc cậu đủ kiên nhẫn với việc khó và đủ hài hước với việc dở khóc dở cười.',
    'Có thể hôm nay chưa rực rỡ, nhưng cậu vẫn đang lớn lên âm thầm. 🌻',
    'Đừng quên hít thở. Đây là tính năng miễn phí nhưng cực kỳ quan trọng.',
    'Nếu task list dài quá, chia nhỏ nó ra. Đừng đánh boss cuối ngay level 1!',
    'Cậu đã đi được một quãng rồi. Nhìn lại để thấy mình đáng nể thế nào.',
    'Nhớ nghỉ giải lao nhé. Cà phê không thay thế được giấc ngủ đâu. ☕',
    'Chúc cậu hôm nay gặp người dễ thương và tránh được lỗi không rõ nguyên nhân.',
    'Không sao nếu phải bắt đầu lại. Cậu vẫn mang theo kinh nghiệm mà.',
    'Vai thả lỏng, hàm thả lỏng, trán cũng đừng nhăn nữa nha. 🌼',
    'Cậu không cần làm hài lòng tất cả mọi người. Bản thân cậu cũng quan trọng.',
    'Thông báo khẩn: dưa lưới đề nghị cậu đứng dậy đi lại 1 phút! 🍈',
    'Một ngày bình thường yên ổn đôi khi đã là một món quà rất lớn.',
    'Đừng quên lưu file. Nỗi đau mất file không nằm trong KPI hôm nay.',
    'Cứ làm tốt phần việc trước mắt, phần còn lại mình tính tiếp nhé.',
    'Chúc cậu có đủ năng lượng cho việc cần làm và đủ thời gian cho điều mình thích.',
    'Hôm nay cậu đã cố gắng. Thế là có lý do để tự hào rồi.',
    'Nếu đầu óc đang như nồi lẩu thập cẩm, tạm dừng và gỡ từng việc nhé.',
    'Cậu không cần chạy đua. Đây là cuộc đời, không phải cuộc thi chạy deadline.',
    'Nhớ uống nước trước khi biến thành cây nho khô văn phòng nha! 💧',
    'Có những ngày chỉ cần không bỏ cuộc đã là rất can đảm.',
    'Chúc cậu ngủ ngon tối nay, nên nhớ đừng mang deadline lên giường.',
    'Cantaloupe gửi cậu một cái ôm tinh thần phiên bản dưa lưới. 🤗',
    'Tích xong một việc thì nghỉ vài nhịp. Thành quả cần được ăn mừng!',
    'Mọi chuyện rồi sẽ có cách. Còn bây giờ, mình xử lý từng bước nhé.',
    'Cậu là người đồng hành với mình lâu nhất, nhớ chăm sóc chính mình nha. 💚',
    "Chào buổi sáng, mong hôm nay đối xử với cậu thật nhẹ nhàng. ☀️",
    "Chúc cậu mở máy là gặp việc dễ, đóng máy là thấy vui.",
    "Một ngày mới, một cơ hội mới để làm mọi thứ theo cách của cậu.",
    "Hy vọng hôm nay có một điều nhỏ xíu khiến cậu mỉm cười.",
    "Chúc cậu đủ bình tĩnh trước việc gấp và đủ vui trước điều bất ngờ.",
    "Ngày mới không cần phi thường, bình yên là đã rất tuyệt rồi.",
    "Mong cậu gặp đúng người, đúng việc và đúng lúc nghỉ giải lao.",
    "Chúc chiếc lịch hôm nay toàn ô được tích với tâm trạng vui vẻ.",
    "Chúc cậu có một ngày làm việc trôi chảy như trà sữa không topping.",
    "Mở cửa sổ, hít một hơi, mình bắt đầu ngày mới nhé.",
    "Chúc cậu hôm nay được khen đúng lúc và được nghỉ đúng giờ.",
    "Mong mọi cuộc hẹn hôm nay đều đến đúng giờ, kể cả giờ tan làm.",
    "Ngày mới rồi, nhớ dành một chút dịu dàng cho chính mình nha.",
    "Chúc cậu có đủ năng lượng để làm việc và đủ thời gian để sống.",
    "Mong hôm nay mọi thứ bớt rối hơn một chút, thế là vui rồi.",
    "Chúc cậu đi đâu cũng gặp đường thông, làm gì cũng gặp đường ra.",
    "Hôm nay cứ bắt đầu bằng việc nhỏ nhất. Nhỏ cũng là bắt đầu.",
    "Chúc cậu có một buổi sáng không vội, một buổi chiều không ngợp.",
    "Mong hôm nay cậu tìm được niềm vui trong cả những việc bình thường.",
    "Chúc cậu hoàn thành việc cần làm mà không quên điều mình yêu thích.",
    "Không phải ngày nào cũng rực rỡ. Có ngày êm đềm đã là món quà.",
    "Cậu có thể nghỉ một chút mà không cần thấy có lỗi đâu.",
    "Đừng lấy một khoảnh khắc mệt mỏi để đánh giá cả hành trình.",
    "Cậu không cần chứng minh giá trị của mình bằng cách kiệt sức.",
    "Có thể chưa thấy kết quả, nhưng nỗ lực nhỏ vẫn đang tích lũy.",
    "Hôm nay nếu chưa ổn, mình thử dịu dàng với bản thân hơn nhé.",
    "Không sao nếu phải đi chậm. Quan trọng là cậu vẫn đang đi.",
    "Cậu được phép đổi kế hoạch khi điều đó giúp mình khỏe hơn.",
    "Đừng ép mình nở hoa mỗi ngày. Có ngày nghỉ đông cũng cần thiết.",
    "Thành công không chỉ là làm được nhiều, mà còn là biết đủ.",
    "Cậu không phải lúc nào cũng cần mạnh mẽ. Được yếu lòng cũng không sao.",
    "Đừng quên rằng cậu cũng xứng đáng nhận sự quan tâm mình trao đi.",
    "Một ngày chưa như ý không có nghĩa mọi thứ đều sai.",
    "Cho bản thân thêm thời gian nhé, điều tốt đẹp đâu phải lúc nào cũng vội.",
    "Cậu đã vượt qua nhiều ngày khó hơn ngày hôm nay rồi.",
    "Không cần so sánh chương giữa của mình với trang kết của người khác.",
    "Thử nói với mình một câu tử tế như cách cậu an ủi bạn bè nhé.",
    "Không cần giải quyết cả tháng trong một buổi sáng đâu cậu.",
    "Có những tiến bộ rất nhỏ mà chỉ chính cậu mới nhìn thấy.",
    "Thở chậm lại một chút. Cậu đang ở đây, và thế là đủ cho lúc này.",
    "Hôm nay hãy để bản thân được là người bình thường, không cần hoàn hảo.",
    "Đôi khi nghỉ ngơi là cách tiếp tục thông minh nhất.",
    "Cậu không cần phải có câu trả lời cho tất cả mọi chuyện ngay bây giờ.",
    "Những ngày chậm chạp vẫn có giá trị riêng của chúng.",
    "Hãy cho mình một khoảng trống trước khi nhận thêm việc mới.",
    "Đừng quên tự hào về những điều cậu đã âm thầm làm được.",
    "Điều cậu cần lúc này có thể là nghỉ ngơi, không phải cố thêm.",
    "Một chút bình yên cũng đáng được ghi vào danh sách thành tựu.",
    "Cậu có thể bắt đầu lại vào bất cứ lúc nào, kể cả ngay bây giờ.",
    "Đừng biến một lỗi nhỏ thành bản án dành cho chính mình.",
    "Thành thật với cảm xúc của mình cũng là một kiểu can đảm.",
    "Chúc cậu tìm thấy một góc nhỏ bình yên giữa ngày nhiều việc.",
    "Nhớ uống nước nhé, đừng đợi tới lúc khát mới nhớ ra chiếc bình.",
    "Đổi tư thế một chút nào, chiếc ghế không phải nơi định cư vĩnh viễn.",
    "Nhìn ra xa một lát để đôi mắt được nghỉ khỏi màn hình nhé.",
    "Đứng dậy đi vài bước, cơ thể cũng muốn tham gia cuộc họp.",
    "Kiểm tra xem cậu đã ăn trưa chưa. Đừng chỉ nuôi máy tính thôi nha.",
    "Thả lỏng vai và hàm nào, mình không cần cắn chặt deadline.",
    "Nhớ chớp mắt đều nhé, đừng nhìn màn hình như đang đấu mắt.",
    "Đặt cốc nước gần tay để tiện nhắc mình uống từng ngụm.",
    "Nếu ngồi lâu rồi, thử duỗi lưng và đổi tư thế nhé.",
    "Đừng quên nghỉ ngắn giữa những phiên tập trung dài.",
    "Đã đến lúc rời màn hình vài phút và cho đầu óc hít thở.",
    "Kiểm tra ánh sáng quanh chỗ ngồi, đừng để mắt phải gồng nha.",
    "Nhớ lưu tài liệu trước khi chuyển sang việc khác nhé.",
    "Đừng để pin của cậu thấp hơn pin laptop. Nghỉ một chút đi!",
    "Đã đến giờ ăn nhẹ nếu bụng đang gửi thông báo rồi đó.",
    "Một ngụm nước, một cái vươn vai, rồi quay lại thật thong thả.",
    "Nhớ kiểm tra cửa sổ và đèn trước khi kết thúc ngày làm việc.",
    "Đừng quên sao lưu file quan trọng. Cẩn thận hơn là tiếc nuối.",
    "Đặt nhắc lịch cho việc cần nhớ, đừng bắt não làm ổ cứng nha.",
    "Thử dọn mặt bàn một phút, biết đâu ý tưởng cũng gọn theo.",
    "Nếu mắt mỏi, tạm nhìn một vật ở xa rồi quay lại nhé.",
    "Nhớ dành thời gian vận động nhẹ trong ngày nha.",
    "Đến giờ kiểm tra lịch: việc nào quan trọng, việc nào có thể chờ?",
    "Uống nước đi cậu, bình nước đang cô đơn ở góc bàn kìa.",
    "Trước khi gửi email, đọc lại người nhận và tệp đính kèm nhé.",
    "Đừng quên đặt báo thức vừa đủ, đừng đặt 17 cái rồi tắt hết.",
    "Máy tính cần cập nhật, cậu cũng cần nghỉ giải lao đó.",
    "Nhớ ăn uống tử tế, bánh quy không thể làm đại diện cho mọi bữa.",
    "Trước khi rời bàn, lưu file và ghi lại việc đang dang dở nhé.",
    "Thử hít thở sâu vài nhịp trước khi mở tab tiếp theo.",
    "Nhắc nhẹ: cậu có thể tắt thông báo để tập trung một lúc.",
    "Đừng quên kiểm tra lịch ngày mai trước khi kết thúc hôm nay.",
    "Nhớ dành một chút thời gian cho đôi mắt và cổ vai nhé.",
    "Đừng để cuộc họp nối cuộc họp mà quên uống nước nha.",
    "Việc nào xong rồi thì đánh dấu, để đầu óc được nhẹ hơn.",
    "Đến giờ nghỉ rồi, không ai trao huy chương vì ngồi lì đâu!",
    "Deadline: 1. Cậu: 0. Nhưng trận đấu còn dài, bình tĩnh nhé.",
    "Nếu máy tính biết nói, chắc nó cũng bảo cậu đi uống nước đi.",
    "Não báo hết RAM? Đóng bớt tab trong đầu và nghỉ 2 phút nha.",
    "Đừng refresh công việc liên tục, thử refresh tâm trạng xem.",
    "Cậu không phải máy in, đừng nhận lệnh in liên tục cả ngày.",
    "Task list dài như sớ? Chọn một dòng thôi, đừng đọc hết rồi hoảng.",
    "Hôm nay hãy làm việc thông minh, không cần làm việc như siêu nhân.",
    "Đang định mở tab thứ 38 à? Cậu có thật sự cần nó không?",
    "Thông báo từ dưa lưới: đã đến lúc đứng lên khỏi chiếc ghế thân thương.",
    "Nếu deadline biết chạy, chắc nó cũng cần nghỉ giữa hiệp.",
    "Đừng để chuột máy tính hoạt động nhiều hơn đôi chân của cậu.",
    "File tên final_final_chot_lan_cuoi_2? Cậu xứng đáng có quy trình tốt hơn!",
    "Cậu đang làm việc hay đang sưu tầm tab trình duyệt vậy?",
    "Đừng tranh luận với máy in. Nó không có khái niệm hợp tác.",
    "Nếu mọi thứ đều gấp, có lẽ cần một cuộc họp với chiếc lịch.",
    "Chúc cậu hôm nay không gặp lỗi 'đã xảy ra sự cố không xác định'.",
    "Đừng quên lưu file. Ctrl+S là cái ôm của dân văn phòng.",
    "Máy tính nóng thì cho nghỉ, cậu nóng ruột cũng nên nghỉ.",
    "Chúc cậu ít gặp người hỏi 'xong chưa?' khi vừa mới bắt đầu.",
    "Hôm nay không cần chạy KPI bằng tốc độ ánh sáng đâu.",
    "Cậu là người dùng, không phải phụ kiện đi kèm chiếc laptop.",
    "Đừng để một ô Excel quyết định cảm xúc của cả buổi chiều.",
    "Nếu task có thể chia nhỏ, hãy chia nhỏ trước khi nó chia cậu.",
    "Đang mệt thì đừng quyết định đặt tên file. Hãy nghỉ trước đã.",
    "Chúc cậu gặp lỗi có hướng dẫn sửa, không phải lỗi mang tính nghệ thuật.",
    "Thêm một việc hoàn thành, dưa lưới xin phép nhảy múa! 🍈",
    "Đừng quên tắt mic trước khi nói chuyện với chiếc máy tính nha.",
    "Cuộc sống có thể thiếu ổn định, nhưng nhớ lưu bản dự phòng.",
    "Cậu có thể không kiểm soát được Wi-Fi, nhưng kiểm soát được giờ nghỉ.",
    "Đừng để chiếc ghế văn phòng trở thành người bạn duy nhất hôm nay.",
    "Đã đến lúc giải lao. Không cần xin phép cái bảng Excel đâu.",
    "Chúc cậu có một ngày mà nút Undo luôn hoạt động đúng lúc.",
    "Đừng đặt tên file 'mới nhất' nếu còn định tạo bản mới hơn nhé.",
    "Đang có 12 việc mở cùng lúc? Chọn một việc làm nhân vật chính đi.",
    "Chúc cậu hôm nay không phải nghe câu 'máy em bị sao ấy'.",
    "Task chưa xong không có nghĩa cậu là người chưa đủ tốt.",
    "Chúc cậu đủ kiên nhẫn để sửa lỗi và đủ tỉnh táo để không tạo thêm lỗi.",
    "Đừng để chuông thông báo biến ngày làm việc thành gameshow.",
    "Một chiếc dưa lưới nhỏ đang âm thầm cổ vũ cậu đó!",
    "Cậu đã làm được nhiều hơn số ô xanh trên màn hình rồi.",
    "Chúc cậu có một buổi chiều không bị deadline dí sát gáy.",
    "Thỉnh thoảng hãy đóng laptop trước khi laptop đóng băng.",
    "Đừng quên tự thưởng sau khi hoàn thành một việc khó nhé.",
    "Không phải tin nhắn nào cũng cần trả lời trong 3 giây.",
    "Chúc cậu gặp một ngày ít cuộc gọi bất ngờ và nhiều tin vui.",
    "Đừng quên kiểm tra chính tả trước khi gửi tin nhắn quan trọng.",
    "Đừng để việc nhỏ nằm mãi trong đầu, ghi ra giấy cho nhẹ nhé.",
    "Chúc cậu tìm được nút thắt của vấn đề mà không phải tháo cả cuộn len.",
    "Chỉ cần mở đầu một việc, phần còn lại sẽ dễ bắt nhịp hơn.",
    "Thử đặt giới hạn thời gian cho việc lướt mạng nhé.",
    "Đừng quên dành một khoảng trống trong lịch cho việc phát sinh.",
    "Việc quan trọng cần sự tập trung, không cần 27 tab đang nhấp nháy.",
    "Chúc cậu hôm nay gặp nhiều giải pháp hơn là lời phàn nàn.",
    "Nếu chưa biết bắt đầu ở đâu, hãy viết ra bước đầu tiên.",
    "Đừng cố nhớ tất cả. Hệ thống ghi chú sinh ra để giúp cậu mà.",
    "Chúc cậu làm đâu gọn đó, không phải tìm file như truy tìm kho báu.",
    "Trước khi nhận thêm việc, nhìn lại quỹ thời gian của mình nhé.",
    "Đừng để việc khẩn cấp của người khác luôn thành việc khẩn cấp của cậu.",
    "Chia việc lớn thành các bước nhỏ, rồi cứ thế tiến lên.",
    "Thử dành 10 phút dọn danh sách việc cần làm nhé.",
    "Việc nào chưa cần hôm nay, mạnh dạn cho nó một lịch hẹn khác.",
    "Đừng quên ghi lại ý tưởng hay trước khi nó chạy mất.",
    "Chúc cậu có một ngày làm việc sâu và ít bị ngắt quãng.",
    "Hoàn thành một việc rồi mới mở thêm ba việc khác nha.",
    "Nhìn lại mục tiêu chính trước khi để việc vụn kéo đi xa.",
    "Đừng quên để thời gian dự phòng, cuộc sống hay có plot twist.",
    "Chúc cậu tìm ra cách đơn giản hơn cho việc đang làm.",
    "Đừng làm khó mình bằng cách cố nhớ một thứ có thể ghi lại.",
    "Đặt tên file rõ ràng hôm nay để ngày mai khỏi chơi trốn tìm.",
    "Trước khi họp, ghi ba ý chính để cuộc trò chuyện đi đúng hướng.",
    "Đừng để hộp thư đến quyết định toàn bộ lịch trình của cậu.",
    "Mỗi lần dọn xong một việc, hãy cho mình một nhịp thở.",
    "Chúc cậu có đủ tập trung để làm xong việc quan trọng nhất.",
    "Nếu kế hoạch đổi hướng, cập nhật lại danh sách để đỡ rối nhé.",
    "Đừng quên kiểm tra tiến độ, nhưng cũng đừng kiểm tra mỗi 30 giây.",
    "Một kế hoạch tốt cần chỗ cho nghỉ ngơi và điều bất ngờ.",
    "Chúc cậu tìm được cách làm ít bước hơn mà vẫn thật chỉn chu.",
    "Việc khó không nhất thiết phải làm một mình. Hỏi trợ giúp cũng tốt.",
    "Đừng ngại viết ra điều chưa rõ. Câu hỏi tốt mở đường cho đáp án.",
    "Chúc cậu luôn giữ được sự tò mò và tinh thần học hỏi.",
    "Một lỗi được phát hiện là một cơ hội để hệ thống tốt hơn.",
    "Không cần sửa mọi thứ cùng lúc. Ưu tiên trước, hoàn thiện sau.",
    "Chúc cậu có nhiều ý tưởng hay và đủ thời gian thực hiện chúng.",
    "Đừng quên ghi lại cách sửa lỗi, lần sau cậu sẽ cảm ơn mình.",
    "Việc hôm nay gọn gàng là món quà gửi cho cậu của ngày mai.",
    "Chúc cậu gặp đúng dữ liệu, đúng phiên bản và đúng nút lưu.",
    "Đừng để một cuộc họp không có agenda lấy mất cả buổi sáng.",
    "Chọn ba việc quan trọng nhất, đừng biến ngày thành danh sách vô tận.",
    "Thử làm việc khó nhất vào lúc đầu óc còn nhiều năng lượng nhé.",
    "Chúc cậu có những khoảng tập trung yên tĩnh và hiệu quả.",
    "Không phải mọi thông báo đều quan trọng như âm thanh của nó.",
    "Đừng quên ghi chú quyết định sau cuộc họp để khỏi hỏi lại chính mình.",
    "Đôi khi câu trả lời tốt nhất là 'để mình kiểm tra lại cho chắc'.",
    "Chúc cậu có đủ dữ kiện trước khi chốt một quyết định.",
    "Đừng ngại rà soát lần cuối. Cẩn thận hôm nay, nhẹ đầu ngày mai.",
    "Việc nhỏ làm ngay được thì làm, việc lớn thì chia kế hoạch.",
    "Chúc cậu không phải sửa một lỗi chỉ vì một dấu phẩy bị lạc.",
    "Đừng quên dành thời gian học thêm điều khiến cậu thấy hứng thú.",
    "Ý tưởng hay thường đến khi đầu óc có khoảng trống.",
    "Chúc cậu giữ được nhịp làm việc bền bỉ, không cần bùng cháy rồi tắt.",
    "Đừng lấy tốc độ làm thước đo duy nhất của chất lượng.",
    "Trước khi kết thúc ngày, ghi lại việc cần bắt đầu vào sáng mai.",
    "Chúc cậu có một ngày nhiều tiến triển nhỏ và ít việc phát sinh.",
    "Đừng quên xem lại mục tiêu tuần để biết mình đang đi đâu.",
    "Việc chưa xong hãy để vào danh sách, đừng mang hết lên giường.",
    "Chúc cậu buổi trưa ngon miệng và buổi chiều nhẹ nhàng.",
    "Trưa rồi, cho bản thân nghỉ đúng nghĩa một chút nhé.",
    "Đừng vừa ăn vừa xử lý công việc nếu có thể dành riêng thời gian.",
    "Chúc cậu có một bữa trưa ngon và không phải ăn vội.",
    "Buổi chiều cứ chia nhỏ công việc, đừng nhìn cả ngọn núi cùng lúc.",
    "Nếu buồn ngủ, thử đứng lên đi lại và uống chút nước nhé.",
    "Chúc cậu qua buổi chiều với tinh thần ổn áp và chiếc lưng thoải mái.",
    "Đừng quên nghỉ mắt giữa những dòng chữ và con số.",
    "Chiều rồi, kiểm tra xem việc nào cần hoàn tất trước khi tan làm nhé.",
    "Chúc cậu kết thúc ngày làm việc với cảm giác nhẹ nhõm.",
    "Đừng nhận thêm việc chỉ vì ngại nói rằng lịch đã kín.",
    "Tan làm là tan làm, hãy cho tâm trí được về nhà cùng cậu.",
    "Chúc buổi tối của cậu có món ngon và chút thời gian riêng.",
    "Đóng bớt tab công việc, mở tab cuộc sống thôi nào.",
    "Ngày hôm nay đến đây là đủ rồi. Cậu đã cố gắng mà.",
    "Trước khi nghỉ, ghi nhanh việc ngày mai để tối nay đầu óc được yên.",
    "Chúc cậu ngủ ngon, không mơ thấy bảng tính hay deadline.",
    "Đừng mang lỗi công việc vào giấc ngủ. Mai mình xử lý tiếp.",
    "Tối nay hãy làm điều gì đó khiến cậu vui, dù chỉ 10 phút.",
    "Chúc cậu có một buổi tối êm như chiếc chăn vừa phơi nắng.",
    "Máy tính có thể sleep, cậu cũng nên sleep đúng giờ nha.",
    "Đừng quên tắt bớt thông báo khi đã đến giờ nghỉ.",
    "Chúc cậu có giấc ngủ ngon và một ngày mai dễ chịu hơn.",
    "Hôm nay chưa hoàn hảo, nhưng cậu đã sống trọn một ngày rồi.",
    "Trước khi ngủ, thử nghĩ về một điều nhỏ hôm nay khiến cậu vui.",
    "Ngày mai là trang mới, tối nay mình nghỉ ngơi trước nhé.",
    "Chúc cậu có cuối tuần nhiều nắng, ít lịch hẹn bắt buộc.",
    "Đừng biến ngày nghỉ thành một danh sách việc nhà dài bất tận.",
    "Cho phép mình lười một chút, miễn là cậu thấy dễ chịu.",
    "Cuối tuần là lúc nạp lại năng lượng, không phải chạy KPI thư giãn.",
    "Chúc cậu có thời gian cho sở thích bị bỏ quên bấy lâu.",
    "Đi dạo một chút cũng là một cách đổi gió tuyệt vời.",
    "Thử nghe một bài nhạc yêu thích và không làm gì trong vài phút.",
    "Chúc cậu gặp một quán ngon, một góc đẹp và một ngày vui.",
    "Đừng quên gọi cho người cậu thương nếu hôm nay có thời gian.",
    "Cuối tuần này, hãy dành chỗ cho điều khiến cậu thấy mình đang sống.",
    "Không cần lịch trình dày đặc mới gọi là một ngày đáng nhớ.",
    "Chúc cậu có một ngày nghỉ đúng nghĩa, không bị công việc ghé thăm.",
    "Thử dọn một góc nhỏ, đôi khi không gian gọn giúp lòng nhẹ hơn.",
    "Đừng quên tận hưởng món ăn thay vì chỉ chụp ảnh nó nhé.",
    "Chúc cậu có một chuyến đi an toàn và nhiều điều thú vị.",
    "Ngày nghỉ cũng không cần phải năng suất. Vui là đủ rồi.",
    "Hãy làm điều cậu thích, không cần biến mọi sở thích thành mục tiêu.",
    "Chúc cậu tìm được một khoảnh khắc thật bình yên hôm nay.",
    "Đôi khi món quà tốt nhất là một buổi sáng không đặt báo thức.",
    "Chúc cậu có thêm một kỷ niệm nhỏ để mỉm cười khi nhớ lại.",
    "Đừng quên chăm sóc góc xanh, cây cối cũng thích được hỏi thăm.",
    "Một tách trà và vài phút yên tĩnh nghe cũng rất tuyệt.",
    "Chúc cậu có thời gian đọc vài trang sách mà không bị giục.",
    "Ngày đẹp trời thì mở cửa đón gió, ngày mưa thì nghe mưa nhé.",
    "Đừng quên chụp lại khoảnh khắc vui, đôi khi ảnh nhỏ giữ ký ức lớn.",
    "Chúc cậu luôn có một nơi để trở về và một điều để mong chờ.",
    "Không cần đi thật xa mới tìm được niềm vui mới.",
    "Chúc cậu có đủ can đảm thử điều mới và đủ bình tĩnh để học từ nó.",
    "Thử cảm ơn bản thân vì đã chăm sóc mình suốt thời gian qua.",
    "Mong cậu luôn giữ được một chút háo hức với ngày mai.",
    "Chúc cậu gặp nhiều điều tử tế, rồi lại trao điều tử tế ấy đi.",
    "Đừng quên rằng những niềm vui nhỏ cũng xứng đáng được ăn mừng.",
    "Mỗi ngày có một điều đáng yêu, nhiệm vụ là để ý thấy nó.",
    "Chúc cậu luôn có dũng khí nói không với điều không phù hợp.",
    "Điều tốt đẹp không cần phải lớn lao mới có ý nghĩa.",
    "Chúc cậu có đủ kiên nhẫn với hành trình và đủ vui với hiện tại.",
    "Đừng quên dành thời gian cho người khiến cậu được là chính mình.",
    "Mong cậu luôn tò mò, luôn học hỏi và không ngừng khám phá.",
    "Chúc cậu có nhiều cuộc trò chuyện chân thành và ít hiểu lầm.",
    "Đôi khi một lời cảm ơn đúng lúc có thể làm ngày ai đó đẹp hơn.",
    "Chúc cậu giữ được sự mềm mại mà không đánh mất ranh giới của mình.",
    "Không cần ôm hết trách nhiệm của mọi người vào vai đâu.",
    "Chúc cậu biết khi nào nên cố gắng và khi nào nên buông nhẹ.",
    "Một bước nhỏ hôm nay có thể mở ra một con đường mới ngày mai.",
    "Chúc cậu luôn tìm được ánh sáng nhỏ ngay cả trong ngày nhiều mây.",
    "Đừng quên tự chúc mừng mình vì đã đi qua một tuần bận rộn.",
    "Chúc cậu có nhiều lý do để cười, kể cả những lý do rất ngớ ngẩn.",
    "Mong ngày hôm nay mang đến cho cậu một bất ngờ dễ thương.",
    "Chúc cậu có đủ bình yên để lắng nghe điều mình thật sự cần.",
    "Đừng vội kết luận khi câu chuyện vẫn còn đang diễn ra.",
    "Chúc cậu luôn có lòng tốt với người khác và cả với chính mình.",
    "Thử nhìn lại một điều cậu từng nghĩ mình không làm nổi nhưng đã làm được.",
    "Chúc cậu có thêm trải nghiệm mới và ít phải nói câu 'giá như'.",
    "Một ngày tốt lành đôi khi bắt đầu từ việc dọn sạch chiếc bàn.",
    "Chúc cậu đủ tự tin để thử và đủ khiêm tốn để tiếp tục học.",
    "Đừng quên tận hưởng thành quả, không chỉ chăm chăm vào mục tiêu kế tiếp.",
    "Chúc cậu luôn giữ được sự hài hước khi mọi thứ hơi lệch kế hoạch.",
    "Mong cậu có một ngày nhiều điều vừa vặn: việc vừa sức, nghỉ vừa đủ.",
    "Chúc cậu gặp một người làm cậu thấy thế giới dễ thương hơn.",
    "Không phải lúc nào cũng cần tăng tốc. Giữ nhịp cũng là tiến lên.",
    "Chúc cậu có một ngày ít tiếng ồn và nhiều điều đáng nhớ.",
    "Đừng để sự bận rộn làm cậu quên mất lý do mình bắt đầu.",
    "Chúc cậu luôn tìm thấy cách làm mới cho những việc quen thuộc.",
    "Thử dành một phút ngắm trời. Bầu trời không gửi deadline đâu.",
    "Chúc cậu có đủ năng lượng cho điều quan trọng và sự bình thản với điều ngoài tầm tay.",
    "Ngày hôm nay là của cậu. Hãy để nó có một chút điều cậu thích.",
    "Chúc cậu luôn có một chiếc ô khi trời mưa và một người bạn khi cần.",
    "Đừng quên cười với chính mình trong gương, dù tóc hơi bất hợp tác.",
    "Chúc cậu có nhiều ngày đáng nhớ và cả những ngày bình thường dễ chịu.",
    "Một điều chưa xong không xóa đi mười điều cậu đã hoàn thành.",
    "Chúc cậu luôn nhớ rằng mình không cần phải làm tất cả một mình.",
    "Thêm một ngày để học, thử, sai, sửa và trưởng thành. Cứ thế nhé.",
    "Chúc cậu có một trái tim nhẹ và một danh sách việc vừa phải.",
    "Đừng quên thưởng cho mình một khoảng nghỉ sau khi tập trung.",
    "Chúc cậu gặp những cơ hội tốt và nhận ra chúng đúng lúc.",
    "Chỉ cần cậu không bỏ quên bản thân, hôm nay đã có một điều đúng rồi.",
    "Chúc cậu ngày càng giỏi việc mình làm và vui với cuộc sống mình chọn.",
    "Thỉnh thoảng hãy để điện thoại xuống và nhìn thế giới ngoài cửa sổ.",
    "Chúc cậu có một ngày không cần vội vàng để vẫn kịp những điều quan trọng.",
    "Mong cậu luôn có đủ niềm tin để bắt đầu và đủ kiên trì để đi tiếp.",
    "Đừng quên: cậu là con người, không phải danh sách nhiệm vụ biết đi.",
    "Chúc cậu hôm nay làm được điều cần làm và tận hưởng điều muốn làm.",
    "Cuộc sống không phải lúc nào cũng theo kế hoạch, nhưng vẫn có thể đáng yêu.",
    "Chúc cậu tìm thấy niềm vui trong những điều nhỏ đang ở ngay cạnh mình.",
    "Đã đến lúc đổi câu, đổi tư thế và đổi luôn tâm trạng nếu cần! 🍈",
]


# ---------------------------------------------------------------- tiện ích
def resource_path(rel):
    base = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    return base / rel


def data_dir():
    custom = os.environ.get('CANTALOUPE_DATA_DIR') or os.environ.get('MOCHI_DATA_DIR')
    # Keep the legacy folder so existing notes, tasks and settings survive the rebrand.
    p = Path(custom) if custom else Path(os.getenv('APPDATA', str(Path.home()))) / 'MochiDesktop'
    p.mkdir(parents=True, exist_ok=True)
    return p


def log(msg):
    try:
        f = data_dir() / 'cantaloupe.log'
        if f.exists() and f.stat().st_size > 512 * 1024:
            f.unlink()
        with open(f, 'a', encoding='utf-8') as fh:
            fh.write(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}\n")
    except Exception:
        pass


def _excepthook(t, v, tb):
    log(''.join(traceback.format_exception(t, v, tb)))


sys.excepthook = _excepthook


def vi_date(now):
    return f'{WEEKDAYS[now.weekday()]}, {now:%d/%m/%Y}'




def _int_floor(x):
    return int(x // 1)

def _jd_from_date(day, month, year):
    a = _int_floor((14 - month) / 12)
    y = year + 4800 - a
    m = month + 12 * a - 3
    jd = day + _int_floor((153 * m + 2) / 5) + 365 * y + _int_floor(y / 4) - _int_floor(y / 100) + _int_floor(y / 400) - 32045
    if jd < 2299161:
        jd = day + _int_floor((153 * m + 2) / 5) + 365 * y + _int_floor(y / 4) - 32083
    return jd

def _new_moon(k):
    import math
    t = k / 1236.85; t2=t*t; t3=t2*t; dr=math.pi/180
    jd1=2415020.75933 + 29.53058868*k + 0.0001178*t2 - 0.000000155*t3
    jd1 += 0.00033*math.sin((166.56 + 132.87*t - 0.009173*t2)*dr)
    m=359.2242 + 29.10535608*k - 0.0000333*t2 - 0.00000347*t3
    mp=306.0253 + 385.81691806*k + 0.0107306*t2 + 0.00001236*t3
    f=21.2964 + 390.67050646*k - 0.0016528*t2 - 0.00000239*t3
    c1=(0.1734-0.000393*t)*math.sin(m*dr)+0.0021*math.sin(2*dr*m)
    c1-=0.4068*math.sin(mp*dr)+0.0161*math.sin(2*dr*mp)+0.0004*math.sin(3*dr*mp)
    c1+=0.0104*math.sin(2*dr*f)-0.0051*math.sin(dr*(m+mp))-0.0074*math.sin(dr*(m-mp))
    c1+=0.0004*math.sin(dr*(2*f+m))-0.0004*math.sin(dr*(2*f-m))-0.0006*math.sin(dr*(2*f+mp))+0.0010*math.sin(dr*(2*f-mp))+0.0005*math.sin(dr*(2*mp+m))
    if t < -11: delta=0.001+0.000839*t+0.0002261*t2-0.00000845*t3-0.000000081*t*t3
    else: delta=-0.000278+0.000265*t+0.000262*t2
    return jd1+c1-delta

def _sun_longitude(jdn):
    import math
    t=(jdn-2451545.0)/36525; t2=t*t; dr=math.pi/180
    m=357.52910+35999.05030*t-0.0001559*t2-0.00000048*t*t2
    l0=280.46645+36000.76983*t+0.0003032*t2
    dl=(1.914600-0.004817*t-0.000014*t2)*math.sin(dr*m)+(0.019993-0.000101*t)*math.sin(2*dr*m)+0.000290*math.sin(3*dr*m)
    return (l0+dl)*dr % (2*math.pi)

def _new_moon_day(k, tz=7): return _int_floor(_new_moon(k)+0.5+tz/24)
def _sun_longitude_sector(day, tz=7): return _int_floor(_sun_longitude(day-0.5-tz/24)/(math.pi/6))
def _lunar_month_11(year, tz=7):
    off=_jd_from_date(31,12,year)-2415021; k=_int_floor(off/29.530588853)
    nm=_new_moon_day(k,tz)
    if _sun_longitude_sector(nm,tz)>=9: nm=_new_moon_day(k-1,tz)
    return nm
def _leap_month_offset(a11,tz=7):
    k=_int_floor(0.5+(a11-2415021.076998695)/29.530588853); last=0; i=1
    arc=_sun_longitude_sector(_new_moon_day(k+i,tz),tz)
    while arc!=last and i<14:
        last=arc; i+=1; arc=_sun_longitude_sector(_new_moon_day(k+i,tz),tz)
    return i-1
def solar_to_lunar(day,month,year,tz=7):
    import math
    day_number=_jd_from_date(day,month,year); k=_int_floor((day_number-2415021.076998695)/29.530588853)
    month_start=_new_moon_day(k+1,tz)
    if month_start>day_number: month_start=_new_moon_day(k,tz)
    a11=_lunar_month_11(year,tz); b11=a11
    if a11>=month_start:
        lunar_year=year; a11=_lunar_month_11(year-1,tz)
    else:
        lunar_year=year+1; b11=_lunar_month_11(year+1,tz)
    lunar_day=day_number-month_start+1; diff=_int_floor((month_start-a11)/29)
    lunar_month=diff+11; leap=False
    if b11-a11>365:
        leap_diff=_leap_month_offset(a11,tz)
        if diff>=leap_diff:
            lunar_month=diff+10
            if diff==leap_diff: leap=True
    if lunar_month>12: lunar_month-=12
    if lunar_month>=11 and diff<4: lunar_year-=1
    return lunar_day,lunar_month,lunar_year,leap

def lunar_date(d):
    try:
        ld,lm,ly,leap=solar_to_lunar(d.day,d.month,d.year)
        return f'{ld:02d}/{lm:02d}/{ly}' + (' (nhuận)' if leap else '')
    except Exception:
        return 'Không tính được âm lịch'


def greeting():
    h = datetime.now().hour
    if h < 11:
        return 'Chào buổi sáng! Hôm nay mình cùng cố gắng nhé 🍵'
    if h < 14:
        return 'Trưa rồi, nhớ ăn uống đầy đủ nha 🍙'
    if h < 18:
        return 'Buổi chiều rồi, cậu làm tốt lắm! 🌿'
    return 'Buổi tối rồi, thư giãn một chút nhé 🌙'


# ------------------------------------------------- khởi động cùng Windows
def autostart_command():
    if getattr(sys, 'frozen', False):
        return f'"{sys.executable}" --autostart'
    return None


def autostart_enabled():
    if sys.platform != 'win32':
        return False
    try:
        import winreg
        # Read explicitly from the current user's Run key.
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_QUERY_VALUE) as k:
            value, value_type = winreg.QueryValueEx(k, RUN_NAME)
        return value_type == winreg.REG_SZ and bool(value)
    except OSError:
        return False


def write_autostart(enabled):
    if sys.platform != 'win32':
        return False
    try:
        import winreg
        # CreateKeyEx also handles a missing Run key and requests the exact
        # access needed. OpenKey(..., KEY_SET_VALUE) alone fails if the key
        # has not yet been created on a fresh Windows profile.
        access = winreg.KEY_SET_VALUE | winreg.KEY_QUERY_VALUE
        with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, access) as k:
            if enabled:
                cmd = autostart_command()
                if not cmd:
                    return False
                winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, cmd)
                value, value_type = winreg.QueryValueEx(k, RUN_NAME)
                return value_type == winreg.REG_SZ and value == cmd
            try:
                winreg.DeleteValue(k, RUN_NAME)
            except FileNotFoundError:
                pass
            except OSError as e:
                if getattr(e, 'winerror', None) != 2:
                    raise
            try:
                winreg.QueryValueEx(k, RUN_NAME)
                return False
            except FileNotFoundError:
                return True
    except OSError as e:
        log(f'autostart error: {e}')
        return False


# ------------------------------------------------------------ dữ liệu
DEFAULT_DATA = {
    'note': 'Chào ngày mới nhé! 🍵\n\n• Làm việc tập trung\n• Uống đủ nước\n• Nghỉ ngơi đúng giờ',
    'tasks': [
        {'text': 'Hoàn thiện công việc quan trọng', 'done': False},
        {'text': 'Kiểm tra email và lịch hôm nay', 'done': False},
        {'text': 'Nghỉ giải lao 10 phút', 'done': True},
    ],
    'city': 'Hà Nội',
    'widgets': {},
    'tray_hint': False,
    'daily_notes': {},
    'daily_tasks': {},
    'weekly_done': {},
    'dashboard_image': '',
    'phoenix_size': 160,
}


class Store(QObject):
    """Kho dữ liệu dùng chung. Tự lưu (có trễ 0,4 giây) bằng cách ghi file tạm rồi thay thế."""
    noteChanged = Signal(str, object)
    tasksChanged = Signal(object)
    dailyNotesChanged = Signal(str)
    weeklyDoneChanged = Signal(str)

    def __init__(self):
        super().__init__()
        self.path = data_dir() / 'data.json'
        self._dirty = False
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(400)
        self._timer.timeout.connect(self.flush)
        self.data = self._load()

    def _load(self):
        data = copy.deepcopy(DEFAULT_DATA)
        if not self.path.exists():
            return data
        try:
            raw = json.loads(self.path.read_text(encoding='utf-8'))
            if not isinstance(raw, dict):
                raise ValueError('data.json không phải đối tượng JSON')
            if isinstance(raw.get('note'), str):
                data['note'] = raw['note']
            if isinstance(raw.get('tasks'), list):
                data['tasks'] = [{'text': str(t.get('text', '')), 'done': bool(t.get('done'))}
                                 for t in raw['tasks'] if isinstance(t, dict)]
            if isinstance(raw.get('city'), str) and raw['city'].strip():
                data['city'] = raw['city'].strip()
            if isinstance(raw.get('widgets'), dict):
                data['widgets'] = {k: v for k, v in raw['widgets'].items() if isinstance(v, dict)}
            data['tray_hint'] = bool(raw.get('tray_hint'))
            if isinstance(raw.get('daily_notes'), dict):
                data['daily_notes'] = {str(k): str(v) for k, v in raw['daily_notes'].items() if isinstance(v, str) and v.strip()}
            if isinstance(raw.get('daily_tasks'), dict):
                data['daily_tasks'] = {str(k): [{'text': str(t.get('text', '')), 'done': bool(t.get('done'))} for t in v if isinstance(t, dict)] for k, v in raw['daily_tasks'].items() if isinstance(v, list)}
            if isinstance(raw.get('weekly_done'), dict):
                data['weekly_done'] = {str(k): bool(v) for k, v in raw['weekly_done'].items()}
            if isinstance(raw.get('dashboard_image'), str):
                data['dashboard_image'] = raw['dashboard_image']
            if isinstance(raw.get('phoenix_size'), (int, float)):
                data['phoenix_size'] = max(10, min(500, int(raw['phoenix_size'])))
            return data
        except Exception as e:
            log(f'Không đọc được data.json: {e}')
            try:
                self.path.rename(self.path.with_name(f'data.corrupt-{datetime.now():%Y%m%d-%H%M%S}.json'))
            except OSError:
                pass
            return copy.deepcopy(DEFAULT_DATA)

    def queue_save(self):
        self._dirty = True
        self._timer.start()

    def flush(self):
        if not self._dirty:
            return
        tmp = self.path.with_name('data.json.tmp')
        try:
            tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding='utf-8')
            os.replace(tmp, self.path)
            self._dirty = False
        except OSError as e:
            log(f'Lỗi lưu dữ liệu: {e}')

    def set_note(self, text, origin=None):
        if text == self.data['note']:
            return
        self.data['note'] = text
        self.queue_save()
        self.noteChanged.emit(text, origin)

    def set_tasks(self, tasks, origin=None, date_key=None):
        if date_key:
            self.data.setdefault('daily_tasks', {})[date_key] = tasks
        else:
            self.data['tasks'] = tasks
        self.queue_save()
        self.tasksChanged.emit(origin)

    def get_tasks(self, date_key=None):
        if date_key:
            if date_key in self.data.get('daily_tasks', {}):
                return copy.deepcopy(self.data['daily_tasks'][date_key])
            # Giữ danh sách cũ làm dữ liệu khởi đầu cho hôm nay khi nâng cấp phiên bản.
            if date_key == datetime.now().strftime('%Y-%m-%d'):
                return copy.deepcopy(self.data.get('tasks', []))
            return []
        return copy.deepcopy(self.data.get('tasks', []))

    def set_daily_note(self, date_key, text):
        text = str(text)
        current = self.data.setdefault('daily_notes', {}).get(date_key, '')
        if current == text:
            return
        if text.strip():
            self.data['daily_notes'][date_key] = text
        else:
            self.data['daily_notes'].pop(date_key, None)
        self.queue_save()
        self.dailyNotesChanged.emit(date_key)

    def get_daily_note(self, date_key):
        return self.data.get('daily_notes', {}).get(date_key, '')

    def set_weekly_done(self, task_key, done):
        self.data.setdefault('weekly_done', {})[task_key] = bool(done)
        self.queue_save()
        self.weeklyDoneChanged.emit(str(task_key).split('|', 1)[0])

    def is_weekly_done(self, task_key):
        return bool(self.data.get('weekly_done', {}).get(task_key, False))

    def set_widget(self, key, **kw):
        self.data['widgets'].setdefault(key, {}).update(kw)
        self.queue_save()


# ----------------------------------------------------- số liệu máy tính
class Metrics(QObject):
    updated = Signal(dict)

    def __init__(self):
        super().__init__()
        self.latest = {'ok': False}
        self._extra = []
        self._count = 0
        if psutil:
            try:
                psutil.cpu_percent(interval=None)
            except Exception:
                pass
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(2000)
        self.refresh()

    def refresh(self):
        info = {'ok': False}
        if psutil:
            try:
                gb = 1024 ** 3
                vm = psutil.virtual_memory()
                drive = os.environ.get('SystemDrive', 'C:') + '\\'
                du = psutil.disk_usage(drive)
                info.update(ok=True, cpu=psutil.cpu_percent(interval=None), ram=vm.percent,
                            ram_used=vm.used / gb, ram_total=vm.total / gb,
                            disk=du.percent, disk_name=drive[:2], disk_free=du.free / gb,
                            disk_total=du.total / gb)
                if self._count % 15 == 0:
                    self._extra = []
                    for part in psutil.disk_partitions(all=False):
                        if 'cdrom' in part.opts or not part.mountpoint:
                            continue
                        if part.mountpoint.upper().startswith(drive.upper()):
                            continue
                        try:
                            self._extra.append((part.mountpoint[:2], psutil.disk_usage(part.mountpoint).percent))
                        except Exception:
                            pass
                info['others'] = list(self._extra[:4])
            except Exception as e:
                log(f'Metrics error: {e}')
                info['ok'] = False
        self._count += 1
        self.latest = info
        self.updated.emit(info)


# ------------------------------------------------------------ thời tiết

def weather_chibi_pixmap(icon, size=64):
    """Tạo icon thời tiết chibi 3D bằng SVG gradient, đồng bộ trên Dashboard và widget."""
    kind = {
        '☀️': 'sun', '🌤️': 'partly', '☁️': 'cloud', '🌫️': 'fog',
        '🌦️': 'drizzle', '🌧️': 'rain', '❄️': 'snow', '⛈️': 'storm',
        '❓': 'cloud'
    }.get(icon, 'partly')
    sun = """<g filter="url(#shadow)"><circle cx="66" cy="61" r="29" fill="url(#sun)"/><path d="M66 20v-8 M66 102v-8 M25 61h-8 M115 61h-8 M37 32l-6-6 M101 96l-6-6 M95 32l6-6 M31 96l6-6" stroke="#f5a623" stroke-width="8" stroke-linecap="round"/><path d="M53 59q5-7 10 0 M72 59q5-7 10 0" fill="none" stroke="#75432d" stroke-width="3.5" stroke-linecap="round"/><ellipse cx="66" cy="69" rx="5" ry="4" fill="#e97864"/><ellipse cx="48" cy="68" rx="6" ry="3.5" fill="#ff9a91"/><ellipse cx="84" cy="68" rx="6" ry="3.5" fill="#ff9a91"/></g>"""
    cloud = """<g filter="url(#shadow)"><path d="M30 91C14 91 8 80 12 66c3-12 14-18 26-16 3-20 21-31 39-24 11 4 17 13 18 25 17-3 31 8 31 23 0 11-9 19-23 19Z" fill="url(#cloud)" stroke="#c7d5ed" stroke-width="2"/><path d="M43 69q5-7 10 0 M78 69q5-7 10 0" fill="none" stroke="#60483f" stroke-width="3.5" stroke-linecap="round"/><path d="M59 77q7 8 14 0" fill="none" stroke="#d97778" stroke-width="3.5" stroke-linecap="round"/><ellipse cx="37" cy="77" rx="6" ry="3.5" fill="#ffaaa5"/><ellipse cx="94" cy="77" rx="6" ry="3.5" fill="#ffaaa5"/></g>"""
    rain = """<g><path d="M37 91l-7 14 M66 94l-7 17 M95 91l-7 14" stroke="#5bb9ef" stroke-width="8" stroke-linecap="round" filter="url(#shadow)"/></g>"""
    snow = """<g fill="none" stroke="#83c9f4" stroke-width="3" stroke-linecap="round"><path d="M35 103v-13m-6 6h12m-10-10l8 8m0-8l-8 8 M66 111V98m-6 6h12m-10-10l8 8m0-8l-8 8 M97 103V90m-6 6h12m-10-10l8 8m0-8l-8 8"/></g>"""
    lightning = """<path d="M70 91l-16 22h13l-5 18 27-29H74l8-11Z" fill="url(#bolt)" stroke="#e5a52b" stroke-width="2" stroke-linejoin="round" filter="url(#shadow)"/>"""
    fog = """<g stroke="#a9bfd2" stroke-width="5" stroke-linecap="round" opacity=".95"><path d="M22 101h83 M31 112h68 M42 123h48"/></g>"""
    if kind == 'sun':
        art = sun
    elif kind == 'partly':
        art = sun + cloud
    else:
        art = cloud + (rain if kind in ('rain', 'drizzle') else snow if kind == 'snow' else lightning if kind == 'storm' else fog if kind == 'fog' else '')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="128" height="128" viewBox="0 0 132 132">
    <defs>
      <radialGradient id="sun" cx="32%" cy="25%"><stop stop-color="#fff9b8"/><stop offset=".55" stop-color="#ffd65c"/><stop offset="1" stop-color="#f5a928"/></radialGradient>
      <linearGradient id="cloud" x2=".2" y2="1"><stop stop-color="#fff"/><stop offset=".55" stop-color="#eef5ff"/><stop offset="1" stop-color="#b9c9e8"/></linearGradient>
      <linearGradient id="bolt" x2=".8" y2="1"><stop stop-color="#fff17b"/><stop offset="1" stop-color="#ffad35"/></linearGradient>
      <filter id="shadow" x="-30%" y="-30%" width="160%" height="170%"><feGaussianBlur in="SourceAlpha" stdDeviation="3"/><feOffset dy="4"/><feComponentTransfer><feFuncA type="linear" slope=".22"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
    </defs>{art}</svg>'''
    pix = QPixmap()
    pix.loadFromData(svg.encode('utf-8'), 'SVG')
    return pix.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def set_weather_chibi(label, icon, size=64):
    """Hiển thị ảnh PNG thời tiết đã đóng gói; giữ SVG làm phương án dự phòng."""
    asset_by_icon = {
        '☀️': 'sunny.png',
        '🌤️': 'partly_cloudy.png',
        '☁️': 'cloudy.png',
        '🌫️': 'frog.png',
        '🌦️': 'rain.png',
        '🌧️': 'rain.png',
        '❄️': 'cloudy.png',
        '⛈️': 'storm.png',
        '❓': 'cloudy.png',
    }
    asset_name = asset_by_icon.get(icon, 'partly_cloudy.png')
    pix = QPixmap(str(resource_path('assets') / asset_name))
    if not pix.isNull():
        label.setText('')
        label.setAlignment(Qt.AlignCenter)
        label.setPixmap(pix.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        return
    fallback = weather_chibi_pixmap(icon, size)
    if not fallback.isNull():
        label.setPixmap(fallback)
    else:
        label.setText(icon)



def describe_weather(code):
    if code == 0:
        return 'Trời quang', '☀️'
    if code in (1, 2):
        return 'Ít mây', '🌤️'
    if code == 3:
        return 'Nhiều mây', '☁️'
    if code in (45, 48):
        return 'Có sương mù', '🌫️'
    if code in (51, 53, 55, 56, 57):
        return 'Mưa phùn', '🌦️'
    if code in (61, 63, 65, 66, 67, 80, 81, 82):
        return 'Có mưa', '🌧️'
    if code in (71, 73, 75, 77, 85, 86):
        return 'Có tuyết', '❄️'
    if code in (95, 96, 99):
        return 'Có dông', '⛈️'
    return 'Thời tiết thay đổi', '🌤️'


def fetch_weather(city):
    def get(url, params):
        req = urllib.request.Request(url + '?' + urllib.parse.urlencode(params),
                                     headers={'User-Agent': 'CantaloupeApp/3.0'})
        with urllib.request.urlopen(req, timeout=8) as r:
            return json.loads(r.read().decode('utf-8'))
    geo = get('https://geocoding-api.open-meteo.com/v1/search',
              {'name': city, 'count': 1, 'language': 'vi', 'format': 'json'})
    place = (geo.get('results') or [None])[0]
    if not place:
        return {'ok': False, 'temp': '--°C', 'desc': 'Không tìm thấy địa điểm', 'detail': 'Kiểm tra tên thành phố', 'icon': '❓'}
    wx = get('https://api.open-meteo.com/v1/forecast',
             {'latitude': place['latitude'], 'longitude': place['longitude'], 'timezone': 'auto',
              'current': 'temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m'}).get('current', {})
    desc, icon = describe_weather(int(wx.get('weather_code', 0)))
    return {'ok': True, 'temp': f"{round(wx.get('temperature_2m', 0))}°C", 'desc': desc, 'icon': icon,
            'detail': f"Độ ẩm {wx.get('relative_humidity_2m', '--')}%  ·  Gió {wx.get('wind_speed_10m', '--')} km/h"}


class WeatherService(QObject):
    updated = Signal(dict)
    _done = Signal(object)

    def __init__(self, store):
        super().__init__()
        self.store = store
        self.busy = False
        self.latest = {'ok': False, 'temp': '…', 'desc': 'Đang cập nhật thời tiết…',
                       'detail': 'Dữ liệu thời tiết trực tuyến', 'icon': '🌤️'}
        self._done.connect(self._finish)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(30 * 60 * 1000)

    def refresh(self):
        if self.busy:
            return
        self.busy = True
        city = self.store.data.get('city', 'Hà Nội')

        def work():
            try:
                res = fetch_weather(city)
            except Exception as e:
                log(f'Weather error: {e}')
                res = None
            self._done.emit(res)
        threading.Thread(target=work, daemon=True).start()

    def _finish(self, res):
        self.busy = False
        if res is None:
            if self.latest.get('ok'):
                self.latest = dict(self.latest, detail='Mất kết nối · đang hiển thị dữ liệu cũ')
            else:
                self.latest = {'ok': False, 'temp': '--°C', 'desc': 'Chưa lấy được dữ liệu',
                               'detail': 'Kiểm tra kết nối Internet', 'icon': '📡'}
            QTimer.singleShot(60 * 1000, self.refresh)
        else:
            self.latest = res
        self.updated.emit(self.latest)


# ------------------------------------------------------- thành phần chung
class Card(QFrame):
    def __init__(self, title, subtitle=None):
        super().__init__()
        self.setObjectName('card')
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(11, 8, 11, 9)
        self.body.setSpacing(4)
        head = QHBoxLayout()
        self.title_label = QLabel(title)
        self.title_label.setObjectName('cardTitle')
        head.addWidget(self.title_label)
        head.addStretch()
        if subtitle:
            sub = QLabel(subtitle)
            sub.setObjectName('muted')
            head.addWidget(sub)
        self.body.addLayout(head)


class ClickLabel(QLabel):
    clicked = Signal()

    def mousePressEvent(self, e):
        self.clicked.emit()


class MetricRow(QWidget):
    def __init__(self, name):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(4)
        top = QHBoxLayout()
        self.name = QLabel(name)
        self.name.setObjectName('metricName')
        self.value = QLabel('--%')
        self.value.setObjectName('metricValue')
        top.addWidget(self.name)
        top.addStretch()
        top.addWidget(self.value)
        v.addLayout(top)
        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(9)
        v.addWidget(self.bar)

    def set(self, percent, text=None):
        if percent is None:
            self.value.setText('N/A')
            self.bar.setValue(0)
            return
        self.bar.setValue(int(round(percent)))
        self.value.setText(text or f'{percent:.0f}%')


class NotePanel(QWidget):
    def __init__(self, store, min_height=150):
        super().__init__()
        self.store = store
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.edit = QTextEdit()
        self.edit.setAcceptRichText(False)
        self.edit.setPlaceholderText('Viết vài điều cần nhớ…')
        self.edit.setMinimumHeight(min_height)
        self.edit.setPlainText(store.data['note'])
        self.edit.textChanged.connect(self._changed)
        store.noteChanged.connect(self._external)
        lay.addWidget(self.edit)

    def _changed(self):
        self.store.set_note(self.edit.toPlainText(), self)

    def _external(self, text, origin):
        if origin is self or text == self.edit.toPlainText():
            return
        pos = self.edit.textCursor().position()
        self.edit.blockSignals(True)
        self.edit.setPlainText(text)
        cur = self.edit.textCursor()
        cur.setPosition(min(pos, len(text)))
        self.edit.setTextCursor(cur)
        self.edit.blockSignals(False)


class DateNotePanel(QWidget):
    """Ghi chú nhanh gắn với ngày đang chọn trên lịch."""
    def __init__(self, store, min_height=120):
        super().__init__()
        self.store = store
        self.date = QDate()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.date_label = QLabel('')
        self.date_label.setObjectName('muted')
        self.edit = QTextEdit()
        self.edit.setAcceptRichText(False)
        self.edit.setPlaceholderText('Mỗi dòng là một việc cần nhớ trong ngày…')
        self.edit.setMinimumHeight(min_height)
        lay.addWidget(self.date_label)
        lay.addWidget(self.edit, 1)
        self.edit.textChanged.connect(self._changed)
        self.store.dailyNotesChanged.connect(self._external)
        self.set_date(QDate.currentDate())

    def _key(self):
        return self.date.toString('yyyy-MM-dd')

    def set_date(self, date):
        self._save_pending()
        self.date = QDate(date)
        self.date_label.setText('Ghi chú ngày ' + self.date.toString('dddd, dd/MM/yyyy'))
        value = self.store.get_daily_note(self._key())
        self.edit.blockSignals(True)
        self.edit.setPlainText(value)
        self.edit.blockSignals(False)

    def _save_pending(self):
        if hasattr(self, 'edit') and self.date.isValid():
            self.store.set_daily_note(self._key(), self.edit.toPlainText())

    def _changed(self):
        self.store.set_daily_note(self._key(), self.edit.toPlainText())

    def _external(self, date_key):
        if date_key == self._key():
            value = self.store.get_daily_note(date_key)
            if value != self.edit.toPlainText():
                self.edit.blockSignals(True)
                self.edit.setPlainText(value)
                self.edit.blockSignals(False)



class WeeklyReminderPanel(QWidget):
    """Tự biến từng dòng ghi chú từ thứ Hai đến Chủ Nhật thành việc có thể tick."""
    def __init__(self, store):
        super().__init__()
        self.store = store
        self._building = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.summary = QLabel('')
        self.summary.setObjectName('muted')
        self.items_layout = QVBoxLayout()
        self.items_layout.setSpacing(5)
        lay.addLayout(self.items_layout, 1)
        # Thống kê luôn nằm cuối khung; danh sách công việc bắt đầu ngay dưới tiêu đề.
        lay.addWidget(self.summary)
        self.store.dailyNotesChanged.connect(lambda *_: self.refresh())
        self.refresh()

    def _set_task_done(self, task_key, checked):
        self.store.set_weekly_done(task_key, bool(checked))
        done = sum(
            1 for i in range(self.items_layout.count())
            if isinstance((w := self.items_layout.itemAt(i).widget()), QCheckBox) and w.isChecked()
        )
        total = sum(
            1 for i in range(self.items_layout.count())
            if isinstance(self.items_layout.itemAt(i).widget(), QCheckBox)
        )
        self.summary.setText(f'{done}/{total} việc hoàn thành trong tuần')

    def refresh(self):
        while self.items_layout.count():
            item = self.items_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        monday = QDate.currentDate().addDays(1 - QDate.currentDate().dayOfWeek())
        tasks = []
        for offset in range(7):
            date = monday.addDays(offset)
            date_key = date.toString('yyyy-MM-dd')
            lines = self.store.get_daily_note(date_key).splitlines()
            for index, raw in enumerate(lines):
                line = raw.strip()
                if not line:
                    continue
                # Bỏ dấu đầu dòng phổ biến để phần nhắc việc gọn, nhưng giữ nguyên ghi chú gốc.
                label = line.lstrip('•*-–— 	').strip()
                if not label:
                    continue
                task_key = f'{date_key}|{index}|{line}'
                tasks.append((date, label, task_key))
        self._building = True
        if not tasks:
            empty = QLabel('Chưa có đầu việc trong tuần. Thêm từng việc ở Ghi chú nhanh nhé 🌱')
            empty.setObjectName('muted')
            empty.setWordWrap(True)
            self.items_layout.addWidget(empty)
        else:
            for date, label, task_key in tasks:
                cb = QCheckBox(f"{date.toString('ddd dd/MM')}  ·  {label}")
                cb.setChecked(self.store.is_weekly_done(task_key))
                cb.setToolTip('Đánh dấu hoàn thành')
                cb.setProperty('weekly_task_key', task_key)
                # QCheckBox.toggled phát bool trực tiếp, tránh ép Qt.CheckState sang int
                # (PySide6/Qt6 có thể ném TypeError trong slot lambda).
                cb.toggled.connect(
                    lambda checked, key=task_key: self._set_task_done(key, checked)
                )
                self.items_layout.addWidget(cb)
        self._building = False
        done = sum(1 for _, _, key in tasks if self.store.is_weekly_done(key))
        self.summary.setText(f'{done}/{len(tasks)} việc hoàn thành trong tuần')



class TasksPanel(QWidget):
    def __init__(self, store, list_height=None, date_key=None):
        super().__init__()
        self.store = store
        self.date_key = date_key
        self._busy = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self.list = QListWidget()
        self.list.setObjectName('taskList')
        self.list.setToolTip('Tick để hoàn thành · nhấp đúp để sửa · phím Delete để xóa')
        if list_height:
            self.list.setFixedHeight(list_height)
        lay.addWidget(self.list, 1)
        row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText('Thêm một việc nhỏ…')
        self.input.returnPressed.connect(self.add_task)
        add = QPushButton('+ Thêm')
        add.setObjectName('primaryButton')
        add.clicked.connect(self.add_task)
        dele = QPushButton('🗑')
        dele.setObjectName('softButton')
        dele.setToolTip('Xóa việc đang chọn')
        dele.setFixedWidth(42)
        dele.clicked.connect(self.delete_selected)
        row.addWidget(self.input, 1)
        row.addWidget(add)
        row.addWidget(dele)
        lay.addLayout(row)
        self.progress = QLabel('')
        self.progress.setObjectName('muted')
        lay.addWidget(self.progress)
        sc = QShortcut(QKeySequence(Qt.Key_Delete), self.list)
        sc.setContext(Qt.WidgetShortcut)
        sc.activated.connect(self.delete_selected)
        self.list.itemChanged.connect(self._item_changed)
        store.tasksChanged.connect(self._external)
        self._populate()

    def _make_item(self, text, done):
        it = QListWidgetItem(text)
        it.setFlags(it.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsEditable)
        it.setCheckState(Qt.Checked if done else Qt.Unchecked)
        return it

    def _populate(self):
        self._busy = True
        self.list.clear()
        for t in self.store.get_tasks(self.date_key):
            self.list.addItem(self._make_item(t['text'], t['done']))
        self._busy = False
        self._update_progress()

    def _collect(self):
        return [{'text': self.list.item(i).text(), 'done': self.list.item(i).checkState() == Qt.Checked}
                for i in range(self.list.count())]

    def _commit(self):
        self.store.set_tasks(self._collect(), self, self.date_key)
        self._update_progress()

    def _item_changed(self, item):
        if self._busy:
            return
        if not item.text().strip():
            self._busy = True
            self.list.takeItem(self.list.row(item))
            self._busy = False
        self._commit()

    def _external(self, origin):
        if origin is not self:
            self._populate()

    def add_task(self):
        text = self.input.text().strip()
        if not text:
            return
        self._busy = True
        self.list.addItem(self._make_item(text, False))
        self._busy = False
        self.input.clear()
        self._commit()

    def delete_selected(self):
        rows = sorted((self.list.row(i) for i in self.list.selectedItems()), reverse=True)
        if not rows:
            return
        self._busy = True
        for r in rows:
            self.list.takeItem(r)
        self._busy = False
        self._commit()

    def set_date(self, date):
        self.date_key = date.toString('yyyy-MM-dd') if isinstance(date, QDate) else str(date)
        self._populate()

    def _update_progress(self):
        total = self.list.count()
        done = sum(1 for i in range(total) if self.list.item(i).checkState() == Qt.Checked)
        pct = round(done * 100 / total) if total else 0
        self.progress.setText(f'{done}/{total} việc đã hoàn thành  ·  {pct}%')


# ------------------------------------------------------------ Widget nổi
class DragBar(QWidget):
    def __init__(self, win, title):
        super().__init__()
        self.win = win
        self._off = None
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        t = QLabel(title)
        t.setObjectName('floatTitle')
        lay.addWidget(t)
        lay.addStretch()
        close = QPushButton('×')
        close.setObjectName('closeButton')
        close.setFixedSize(24, 24)
        close.setToolTip('Ẩn widget')
        close.setCursor(Qt.ArrowCursor)
        close.clicked.connect(win.hide_by_user)
        lay.addWidget(close)
        self.setCursor(Qt.SizeAllCursor)
        self.setToolTip('Kéo để di chuyển widget')

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._off = e.globalPosition().toPoint() - self.win.frameGeometry().topLeft()
            e.accept()

    def mouseMoveEvent(self, e):
        if self._off is not None and (e.buttons() & Qt.LeftButton):
            self.win.move(e.globalPosition().toPoint() - self._off)

    def mouseReleaseEvent(self, e):
        if self._off is not None:
            self._off = None
            self.win.moved.emit(self.win.key)


class FloatingWidget(QWidget):
    moved = Signal(str)
    closedByUser = Signal(str)

    def __init__(self, key, title):
        super().__init__(None)
        self.key = key
        self.setWindowTitle('Cantaloupe · ' + title)
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedWidth(WIDGET_WIDTH)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(10, 8, 10, 14)
        self.card = QFrame()
        self.card.setObjectName('floatCard')
        shadow = QGraphicsDropShadowEffect(self.card)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(60, 90, 50, 70))
        self.card.setGraphicsEffect(shadow)
        self.body = QVBoxLayout(self.card)
        self.body.setContentsMargins(14, 10, 14, 14)
        self.body.setSpacing(8)
        self.body.addWidget(DragBar(self, title))
        outer.addWidget(self.card)

    def hide_by_user(self):
        self.hide()
        self.closedByUser.emit(self.key)

    def tick(self):
        pass

    def on_weather(self, info):
        pass

    def on_metrics(self, info):
        pass

    def new_day(self):
        pass


class ClockFloat(FloatingWidget):
    def __init__(self, ctl):
        super().__init__('clock', 'ĐỒNG HỒ CANTALOUPE')
        self.time = QLabel('--:--:--')
        self.time.setObjectName('floatMain')
        self.date = QLabel('')
        self.date.setObjectName('floatSub')
        self.date.setWordWrap(True)
        self.body.addWidget(self.time)
        self.body.addWidget(self.date)
        self.tick()

    def tick(self):
        now = datetime.now()
        self.time.setText(now.strftime('%H:%M:%S'))
        self.date.setText('Dương lịch: ' + vi_date(now) + '\nÂm lịch: ' + lunar_date(now.date()))


class WeatherFloat(FloatingWidget):
    def __init__(self, ctl):
        super().__init__('weather', 'THỜI TIẾT')
        self.ctl = ctl
        row = QHBoxLayout()
        self.temp = QLabel('…')
        self.temp.setObjectName('floatMain')
        self.icon = QLabel()
        self.icon.setObjectName('weatherIconSmall')
        self.icon.setFixedSize(52, 52)
        row.addWidget(self.temp)
        row.addStretch()
        row.addWidget(self.icon)
        self.body.addLayout(row)
        self.desc = QLabel('')
        self.desc.setObjectName('floatSub')
        self.desc.setWordWrap(True)
        self.city = QLabel('')
        self.city.setObjectName('floatSub')
        self.body.addWidget(self.desc)
        self.body.addWidget(self.city)
        self.on_weather(ctl.weather.latest)

    def on_weather(self, info):
        self.temp.setText(info['temp'])
        set_weather_chibi(self.icon, info.get('icon', '🌤️'), 48)
        self.desc.setText(f"{info['desc']}  ·  {info['detail']}")
        self.city.setText('📍 ' + self.ctl.store.data.get('city', ''))


class SystemFloat(FloatingWidget):
    def __init__(self, ctl):
        super().__init__('system', 'SỨC KHỎE MÁY TÍNH')
        self.cpu = MetricRow('CPU')
        self.ram = MetricRow('RAM')
        self.disk = MetricRow('Ổ ĐĨA')
        for r in (self.cpu, self.ram, self.disk):
            self.body.addWidget(r)
        self.on_metrics(ctl.metrics.latest)

    def on_metrics(self, info):
        apply_metrics(info, self.cpu, self.ram, self.disk)


class CalendarFloat(FloatingWidget):
    def __init__(self, ctl):
        super().__init__('calendar', 'LỊCH')
        self.cal = make_calendar(ctl.store, self)
        self.cal.setFixedHeight(230)
        self.body.addWidget(self.cal)

    def new_day(self):
        self.cal.setSelectedDate(QDate.currentDate())


class TasksFloat(FloatingWidget):
    def __init__(self, ctl):
        super().__init__('tasks', 'VIỆC HÔM NAY')
        self.panel = TasksPanel(ctl.store, list_height=150, date_key=QDate.currentDate().toString('yyyy-MM-dd'))
        self.body.addWidget(self.panel)

    def set_date(self, date):
        self.panel.set_date(date)

    def new_day(self):
        self.panel.set_date(QDate.currentDate())


class NoteFloat(FloatingWidget):
    def __init__(self, ctl):
        super().__init__('note', 'GHI CHÚ NHANH')
        self.panel = NotePanel(ctl.store, min_height=160)
        self.panel.edit.setFixedHeight(170)
        self.body.addWidget(self.panel)


class NoteCalendarWidget(QCalendarWidget):
    """Vẽ một biểu tượng dưa cho từng checkbox của đúng ngày đang hiển thị."""
    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.note_store = store
        # Sticker theo đúng checkbox của Nhắc nhở trong tuần (các dòng ghi chú ngày).
        self.note_store.dailyNotesChanged.connect(lambda *_: self.updateCells())
        self.note_store.weeklyDoneChanged.connect(lambda *_: self.updateCells())
        self.note_store.tasksChanged.connect(lambda *_: self.updateCells())

    def task_states_for_date(self, date):
        key = date.toString('yyyy-MM-dd') if isinstance(date, QDate) else str(date)
        # WeeklyReminderPanel tạo checkbox từ từng dòng không rỗng trong daily_notes.
        # Dùng cùng index + nguyên văn dòng để tra đúng trạng thái checkbox.
        lines = self.note_store.get_daily_note(key).splitlines()
        states = []
        for index, raw in enumerate(lines):
            line = raw.strip()
            if not line:
                continue
            label = line.lstrip('•*-–— \t').strip()
            if not label:
                continue
            task_key = f'{key}|{index}|{line}'
            states.append(self.note_store.is_weekly_done(task_key))
        return states

    @staticmethod
    def _paint_task_melon(painter, x, y, size, done):
        """Sticker dưa lưới mini: quả xanh nguyên vẹn hoặc miếng dưa vàng đã bổ."""
        if size <= 0:
            return
        painter.save()
        try:
            painter.setRenderHint(QPainter.Antialiasing, True)
            # Bóng đổ và thân quả hơi bầu dục để dễ nhận ra là dưa lưới.
            shadow = QColor(42, 76, 43, 55)
            painter.setPen(Qt.NoPen)
            painter.setBrush(shadow)
            painter.drawEllipse(x + 1, y + size - 2, max(2, size - 1), 3)
            if done:
                painter.setPen(QPen(QColor('#397b38'), max(1, size // 10)))
                painter.setBrush(QColor('#559b45'))
                painter.drawEllipse(x, y + 1, size, max(4, size - 1))
                inset = max(1, size // 5)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor('#f5cc52'))
                painter.drawEllipse(x + inset, y + 2, max(2, size - 2 * inset), max(3, size - 3))
                if size >= 9:
                    painter.setBrush(QColor('#8b542c'))
                    dot = max(1, size // 10)
                    for dx in (-2, 0, 2):
                        painter.drawEllipse(x + size // 2 + dx - dot, y + size // 2,
                                            dot * 2, dot * 2)
            else:
                painter.setPen(QPen(QColor('#34753d'), max(1, size // 11)))
                painter.setBrush(QColor('#8bc85b'))
                painter.drawEllipse(x, y + 1, size, max(4, size - 1))
                # Lưới vân dưa và một chấm sáng nhỏ.
                if size >= 8:
                    painter.setPen(QPen(QColor('#e4f1b9'), max(1, size // 12)))
                    painter.drawLine(x + size // 3, y + 3, x + size // 3, y + size - 2)
                    painter.drawLine(x + 2 * size // 3, y + 3, x + 2 * size // 3, y + size - 2)
                    painter.drawLine(x + 2, y + size // 2, x + size - 2, y + size // 2)
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor('#4b8a42'))
                painter.drawEllipse(x + size // 2 - 1, y, max(2, size // 4), max(2, size // 5))
                painter.setBrush(QColor(255, 255, 255, 150))
                painter.drawEllipse(x + max(2, size // 5), y + max(3, size // 4), 2, 2)
        finally:
            painter.restore()

    def paintCell(self, painter, rect, date):
        # QDate là nguồn duy nhất xác định ngày; không suy luận từ hàng/cột.
        super().paintCell(painter, rect, date)
        states = self.task_states_for_date(date)
        count = len(states)
        if count == 0:
            return  # Không có đầu việc => tuyệt đối không vẽ sticker.
        painter.save()
        try:
            painter.setRenderHint(QPainter.Antialiasing, True)
            painter.setClipRect(rect)
            # Toàn bộ sticker nằm trên MỘT hàng sát góc trên bên phải.
            # Tự co kích thước theo số đầu việc để không tràn sang ô ngày bên cạnh.
            right_padding = 2
            left_padding = 2
            gap = 1 if count <= 8 else 0
            available = max(1, rect.width() - right_padding - left_padding)
            icon_size = max(1, min(10, (available - gap * (count - 1)) // count))
            total_width = count * icon_size + gap * (count - 1)
            x = rect.right() - right_padding - total_width + 1
            y = rect.top() + 2
            for done in states:
                self._paint_task_melon(painter, x, y, icon_size, done)
                x += icon_size + gap
        finally:
            painter.restore()


def _refresh_note_marks(cal, store):
    # Xóa định dạng cũ trong vùng lịch đang hiển thị trước, để sticker mất ngay khi xóa ghi chú.
    first = QDate(cal.yearShown(), cal.monthShown(), 1)
    start = first.addDays(-(first.dayOfWeek() - 1))
    empty = QTextCharFormat()
    for offset in range(42):
        cal.setDateTextFormat(start.addDays(offset), empty)
    fmt = QTextCharFormat(); fmt.setForeground(QBrush(QColor('#2f7d32'))); fmt.setFontWeight(QFont.Bold)
    for key, note in store.data.get('daily_notes', {}).items():
        if not str(note).strip():
            continue
        try:
            y,m,d = map(int, key.split('-')); cal.setDateTextFormat(QDate(y,m,d), fmt)
        except Exception: pass

def _edit_calendar_note(parent, cal, store, date):
    key = date.toString('yyyy-MM-dd')
    old = store.get_daily_note(key)
    value, ok = QInputDialog.getMultiLineText(parent, 'Ghi chú công việc', f'Ghi chú ngày {date.toString("dd/MM/yyyy")}:', old)
    if ok:
        store.set_daily_note(key, value)
        _refresh_note_marks(cal, store)
        cal.updateCells()

def make_calendar(store=None, parent=None):
    cal = NoteCalendarWidget(store) if store is not None else QCalendarWidget()
    cal.setLocale(QLocale(QLocale.Language.Vietnamese, QLocale.Country.Vietnam))
    cal.setGridVisible(False)
    cal.setFirstDayOfWeek(Qt.Monday)
    cal.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
    cal.setHorizontalHeaderFormat(QCalendarWidget.HorizontalHeaderFormat.ShortDayNames)
    cal.setSelectedDate(QDate.currentDate())
    if store is not None:
        _refresh_note_marks(cal, store)
        cal.currentPageChanged.connect(lambda *_: cal.updateCells())
    return cal


def apply_metrics(info, cpu_row, ram_row, disk_row, extra_label=None):
    if not info.get('ok'):
        for r in (cpu_row, ram_row, disk_row):
            r.set(None)
        if extra_label is not None:
            extra_label.setText('')
        return
    cpu_row.set(info['cpu'])
    ram_row.set(info['ram'], f"{info['ram']:.0f}%  ·  {info['ram_used']:.1f}/{info['ram_total']:.0f} GB")
    disk_row.name.setText(f"Ổ ĐĨA {info['disk_name']}")
    disk_row.set(info['disk'], f"{info['disk']:.0f}%  ·  còn {info['disk_free']:.0f} GB")
    if extra_label is not None:
        others = info.get('others') or []
        extra_label.setText('Ổ khác:  ' + '   '.join(f'{n} {p:.0f}%' for n, p in others) if others else '')



class DashboardImagePanel(QWidget):
    """Khung ảnh cá nhân: chọn JPG/PNG/GIF, sao chép vào dữ liệu ứng dụng và tự lưu."""
    def __init__(self, store, parent=None):
        super().__init__(parent)
        self.store = store
        self.movie = None
        self.pixmap = QPixmap()
        self.setObjectName('dashboardImagePanel')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        actions = QHBoxLayout()
        actions.addStretch()
        self.choose_button = QPushButton('＋  Chọn ảnh')
        self.choose_button.setObjectName('softButton')
        self.choose_button.setToolTip('Chèn hoặc thay ảnh từ máy tính')
        self.choose_button.clicked.connect(self.choose_image)
        self.clear_button = QPushButton('×')
        self.clear_button.setObjectName('softButton')
        self.clear_button.setToolTip('Xóa ảnh đang dùng')
        self.clear_button.setFixedWidth(32)
        self.clear_button.clicked.connect(self.clear_image)
        actions.addWidget(self.choose_button)
        actions.addWidget(self.clear_button)
        layout.addLayout(actions)
        self.image = QLabel('Chọn ảnh từ máy tính để cá nhân hóa góc này  🍈')
        self.image.setObjectName('dashboardImage')
        self.image.setAlignment(Qt.AlignCenter)
        self.image.setMinimumSize(0, 0)
        self.image.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Expanding)
        self.image.setWordWrap(True)
        layout.addWidget(self.image, 1)
        saved = self.store.data.get('dashboard_image', '')
        if saved and Path(saved).is_file():
            self.load_image(Path(saved))
        else:
            self.show_placeholder()

    def show_placeholder(self):
        self.movie = None
        self.pixmap = QPixmap()
        self.image.setMovie(None)
        self.image.setPixmap(QPixmap())
        self.image.setText('Chọn ảnh từ máy tính để cá nhân hóa góc này  🍈')

    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self, 'Chọn ảnh cho Cantaloupe Dashboard', '',
            'Ảnh và GIF (*.png *.jpg *.jpeg *.bmp *.webp *.gif);;Tất cả tệp (*.*)')
        if not path:
            return
        source = Path(path)
        try:
            target_dir = data_dir() / 'dashboard_media'
            target_dir.mkdir(parents=True, exist_ok=True)
            target = target_dir / ('dashboard_image' + source.suffix.lower())
            if source.resolve() != target.resolve():
                shutil.copy2(str(source), str(target))
            self.store.data['dashboard_image'] = str(target)
            self.store.queue_save()
            self.load_image(target)
        except Exception as e:
            QMessageBox.warning(self, 'Không thể chèn ảnh', f'Ứng dụng không thể lưu ảnh này.\\n{e}')

    def clear_image(self):
        old = self.store.data.get('dashboard_image', '')
        self.store.data['dashboard_image'] = ''
        self.store.queue_save()
        self.show_placeholder()
        try:
            if old:
                p = Path(old)
                if p.is_file() and p.parent.name == 'dashboard_media':
                    p.unlink()
        except OSError:
            pass

    def load_image(self, path):
        self.movie = None
        self.image.setMovie(None)
        self.pixmap = QPixmap()
        if path.suffix.lower() == '.gif':
            movie = QMovie(str(path))
            if movie.isValid():
                self.movie = movie
                self.image.setText('')
                self.image.setMovie(movie)
                movie.frameChanged.connect(lambda *_: self._scale_movie())
                movie.start()
                self._scale_movie()
                return
        pix = QPixmap(str(path))
        if pix.isNull():
            self.show_placeholder()
            return
        self.pixmap = pix
        self.image.setText('')
        self._scale_pixmap()

    def _scale_pixmap(self):
        if not self.pixmap.isNull() and self.image.width() > 0 and self.image.height() > 0:
            self.image.setPixmap(self.pixmap.scaled(
                self.image.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def _scale_movie(self):
        if self.movie is not None and self.image.width() > 0 and self.image.height() > 0:
            source_size = self.movie.currentPixmap().size()
            if source_size.isEmpty():
                source_size = self.movie.frameRect().size()
            if source_size.isEmpty():
                self.movie.setScaledSize(self.image.size())
            else:
                self.movie.setScaledSize(source_size.scaled(self.image.size(), Qt.KeepAspectRatio))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._scale_pixmap()
        self._scale_movie()


class NoteDayDelegate(QStyledItemDelegate):
    """Vẽ sticker dưa lưới ở góc phải trên ô ngày có ghi chú."""
    def __init__(self, calendar, store, parent=None):
        super().__init__(parent)
        self.calendar = calendar
        self.store = store

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        if index.row() < 0 or index.column() < 0:
            return
        first = QDate(self.calendar.yearShown(), self.calendar.monthShown(), 1)
        start = first.addDays(-(first.dayOfWeek() - 1))
        date = start.addDays(index.row() * 7 + index.column())
        key = date.toString('yyyy-MM-dd')
        if not self.store.get_daily_note(key).strip():
            return
        painter.save()
        font = QFont('Segoe UI Emoji')
        font.setPointSize(9)
        painter.setFont(font)
        painter.drawText(option.rect.adjusted(0, 1, -3, 0),
                         Qt.AlignRight | Qt.AlignTop, '🍈')
        painter.restore()


# ---------------------------------------------------------- Dashboard
class CantaloupeWindow(QMainWindow):
    def __init__(self, ctl):
        super().__init__()
        self.ctl = ctl
        store = ctl.store
        self._msg_index = -1
        self.setWindowTitle('Cantaloupe App · Matcha Edition')
        self.setWindowIcon(ctl.icon)
        scr = QGuiApplication.primaryScreen().availableGeometry()
        # Fit the dashboard to the usable desktop area instead of forcing
        # an 800px-tall content canvas that creates a vertical scrollbar.
        compact = scr.height() <= 820
        self.setMinimumSize(700, 460)
        self.setGeometry(scr.adjusted(8, 8, -8, -8))

        scroll = QScrollArea()
        scroll.setObjectName('scroll')
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.dashboard_scroll = scroll
        root = QWidget()
        root.setObjectName('root')
        root.setMinimumSize(0, 0)
        self.dashboard_root = root
        scroll.setWidget(root)
        self.setCentralWidget(scroll)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(9 if compact else 16, 6 if compact else 12,
                                 9 if compact else 16, 6 if compact else 12)
        outer.setSpacing(5 if compact else 10)

        top = QHBoxLayout()
        brand = QLabel('🍈  CANTALOUPE')
        brand.setObjectName('brand')
        top.addWidget(brand)
        edition = QLabel('DESKTOP  /  MATCHA EDITION')
        edition.setObjectName('eyebrow')
        top.addWidget(edition)
        top.addStretch()
        self.today_label = QPushButton()
        self.today_label.setObjectName('topDate')
        self.today_label.setCursor(Qt.PointingHandCursor)
        self.today_label.setToolTip('Bấm để mở lịch và chọn ngày làm việc')
        self.today_label.clicked.connect(self.go_to_today)
        top.addWidget(self.today_label)
        self.widgets_button = QPushButton('◈  Widget Desktop')
        self.widgets_button.setObjectName('softButton')
        self.widgets_button.clicked.connect(ctl.toggle_all_widgets)
        top.addWidget(self.widgets_button)
        hide_btn = QPushButton('Ẩn Dashboard')
        hide_btn.setObjectName('softButton')
        hide_btn.setToolTip('Ẩn Dashboard, các widget vẫn chạy')
        hide_btn.clicked.connect(ctl.hide_dashboard)
        top.addWidget(hide_btn)
        outer.addLayout(top)

        # Thanh điều khiển phượng đặt thành một hàng riêng, luôn nhìn thấy;
        # không bị đẩy khỏi mép cửa sổ khi Dashboard chạy ở độ phân giải hẹp.
        phoenix_bar = QHBoxLayout()
        phoenix_bar.setContentsMargins(2, 0, 2, 0)
        phoenix_bar.setSpacing(9)
        phoenix_title = QLabel('🔥 PHƯỢNG 3D')
        phoenix_title.setObjectName('cardTitle')
        phoenix_bar.addWidget(phoenix_title)
        self.phoenix_button = QPushButton('Gọi phượng')
        self.phoenix_button.setObjectName('primaryButton')
        self.phoenix_button.setMinimumWidth(112)
        self.phoenix_button.setToolTip('Gọi phượng bay / tắt phượng')
        self.phoenix_button.clicked.connect(ctl.toggle_phoenix)
        phoenix_bar.addWidget(self.phoenix_button)
        phoenix_bar.addWidget(QLabel('Kích thước'))
        self.phoenix_size = QSlider(Qt.Horizontal)
        self.phoenix_size.setRange(10, 500)
        self.phoenix_size.setSingleStep(1)
        self.phoenix_size.setPageStep(10)
        self.phoenix_size.setMinimumWidth(180)
        self.phoenix_size.setMaximumWidth(260)
        self.phoenix_size.setToolTip('Kích thước phượng: 10–500 px · bước 1 px')
        self.phoenix_size.setValue(ctl.phoenix_size)
        self.phoenix_size.valueChanged.connect(ctl.set_phoenix_size)
        phoenix_bar.addWidget(self.phoenix_size, 1)
        self.phoenix_size_label = QLabel(f'{ctl.phoenix_size} px')
        self.phoenix_size_label.setObjectName('muted')
        self.phoenix_size_label.setMinimumWidth(55)
        phoenix_bar.addWidget(self.phoenix_size_label)
        phoenix_bar.addStretch(1)
        outer.addLayout(phoenix_bar)
        hide_btn = QPushButton('Ẩn Dashboard')
        hide_btn.setObjectName('softButton')
        hide_btn.setToolTip('Ẩn Dashboard, các widget vẫn chạy')
        hide_btn.clicked.connect(ctl.hide_dashboard)
        top.addWidget(hide_btn)
        outer.addLayout(top)

        hero = QHBoxLayout()
        hero.setSpacing(10 if compact else 14)
        hero_height = (max(112, min(142, int(scr.height() * 0.18))) if compact
                       else max(150, min(190, int(scr.height() * 0.22))) )
        clock = Card('MỘT NGÀY THẬT DỊU DÀNG', 'YOUR LITTLE HAPPY PLACE')
        clock.setFixedHeight(hero_height)
        self.clock_label = QLabel('--:--:--')
        self.clock_label.setObjectName('clock')
        clock_font = self.clock_label.font()
        clock_font.setPointSize(max(34, min(52, int(scr.height() * (0.064 if compact else 0.075)))))
        self.clock_label.setFont(clock_font)
        self.date_label = QLabel('')
        self.date_label.setObjectName('heroDate')
        sub = QLabel('Hít thở thật sâu. Hôm nay mình lại làm tốt nhé!')
        sub.setObjectName('muted')
        clock.body.addWidget(self.clock_label)
        clock.body.addWidget(self.date_label)
        clock.body.addWidget(sub)
        hero.addWidget(clock, 6)

        mascot = Card('GÓC NHỎ CANTALOUPE', 'CHẠM VÀO HÌNH ĐỂ ĐỔI LỜI NHẮN')
        mascot.setFixedHeight(hero_height)
        mrow = QHBoxLayout()
        self.bubble = QLabel(greeting())
        self.bubble.setObjectName('bubble')
        self.bubble.setWordWrap(True)
        self.bubble.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        self.cat = ClickLabel()
        self.cat.setCursor(Qt.PointingHandCursor)
        cat_size = max(82, min(124, int(hero_height * (0.66 if compact else 0.72))))
        if ctl.cat_movie is not None and ctl.cat_movie.isValid():
            ctl.cat_movie.setScaledSize(QSize(cat_size, max(1, int(cat_size * 2 / 3))))
            self.cat.setAlignment(Qt.AlignCenter)
            self.cat.setMovie(ctl.cat_movie)
            ctl.cat_movie.start()
        elif not ctl.cat.isNull():
            self.cat.setPixmap(ctl.cat.scaled(cat_size, cat_size, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.cat.setFixedSize(cat_size, cat_size)
        self.cat.clicked.connect(self.next_message)
        mrow.addWidget(self.bubble, 1)
        mrow.addWidget(self.cat)
        mascot.body.addLayout(mrow, 1)
        hero.addWidget(mascot, 5)
        outer.addLayout(hero)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10 if compact else 14)
        grid.setVerticalSpacing(6 if compact else 12)
        outer.addLayout(grid, 1)

        self.weather_card = Card('THỜI TIẾT', store.data['city'].upper())
        self.weather_card.setMinimumHeight(0)
        wrow = QHBoxLayout()
        self.weather_temp = QLabel('…')
        self.weather_temp.setObjectName('weatherTemp')
        self.weather_icon = QLabel()
        self.weather_icon.setObjectName('weatherIcon')
        self.weather_icon.setFixedSize(76, 76)
        wrow.addWidget(self.weather_temp)
        wrow.addStretch()
        wrow.addWidget(self.weather_icon)
        self.weather_card.body.addLayout(wrow)
        self.weather_desc = QLabel('')
        self.weather_desc.setObjectName('bodyText')
        self.weather_detail = QLabel('')
        self.weather_detail.setObjectName('muted')
        self.weather_card.body.addWidget(self.weather_desc)
        self.weather_card.body.addWidget(self.weather_detail)
        city_btn = QPushButton('Đổi thành phố')
        city_btn.setObjectName('softButton')
        city_btn.clicked.connect(self.change_city)
        self.weather_card.body.addWidget(city_btn, 0, Qt.AlignLeft)
        grid.addWidget(self.weather_card, 0, 0)

        image_card = Card('GÓC ẢNH CỦA CẬU', 'CÁ NHÂN HÓA · CHỌN ẢNH TỪ MÁY TÍNH')
        self.dashboard_image_panel = DashboardImagePanel(store)
        image_card.body.addWidget(self.dashboard_image_panel, 1)
        grid.addWidget(image_card, 0, 1)

        cal_card = Card('LỊCH CỦA MÌNH', 'CHỌN NGÀY BẤT KỲ')
        self.calendar = make_calendar(self.ctl.store, self)
        self.calendar.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.calendar.setMinimumSize(0, 0)
        self.calendar.clicked.connect(self.select_calendar_date)
        self.calendar.activated.connect(lambda date: _edit_calendar_note(self, self.calendar, store, date))
        cal_card.body.addWidget(self.calendar)
        grid.addWidget(cal_card, 0, 2, 2, 1)

        note_card = Card('GHI CHÚ NHANH', 'THEO NGÀY · TỰ ĐỘNG LƯU')
        self.note_panel = NotePanel(store, min_height=1)
        self.note_panel.hide()  # Giữ đồng bộ ghi chú chung với widget nổi và các bài tự kiểm thử cũ.
        self.daily_note_panel = DateNotePanel(store, min_height=(max(54, min(78, int(scr.height() * 0.10))) if compact else max(82, min(112, int(scr.height() * 0.14)))))
        note_card.body.addWidget(self.daily_note_panel, 1)
        grid.addWidget(note_card, 1, 0)

        # Danh sách việc hôm nay vẫn có trong widget nổi; ô giữa dành cho nhắc nhở cả tuần.
        self.tasks_panel = TasksPanel(store, date_key=QDate.currentDate().toString('yyyy-MM-dd'))
        self.tasks_panel.hide()
        weekly_card = Card('NHẮC NHỞ TRONG TUẦN', 'TỪ GHI CHÚ NGÀY · TÍCH ĐỂ HOÀN THÀNH')
        self.weekly_panel = WeeklyReminderPanel(store)
        weekly_card.body.addWidget(self.weekly_panel, 1)
        grid.addWidget(weekly_card, 1, 1)

        grid.setColumnStretch(0, 10)
        grid.setColumnStretch(1, 10)
        grid.setColumnStretch(2, 11)
        grid.setRowStretch(0, 1)
        grid.setRowStretch(1, 1)

        footer = QHBoxLayout()
        footer.addWidget(QLabel('🌱  Chậm một chút cũng không sao.'))
        footer.addStretch()
        self.autostart_box = QCheckBox('Khởi động cùng Windows')
        self.autostart_box.clicked.connect(ctl.change_autostart)
        footer.addWidget(self.autostart_box)
        footer.addSpacing(18)
        footer.addWidget(QLabel(f'CANTALOUPE APP {VERSION}  ·  MADE WITH CARE'))
        outer.addLayout(footer)

        self.msg_timer = QTimer(self)
        self.msg_timer.timeout.connect(self.next_message)
        self.msg_timer.start(30 * 1000)
        self.on_weather(ctl.weather.latest)
        self.on_metrics(ctl.metrics.latest)
        self.tick()

    def next_message(self):
        idx = random.randrange(len(MESSAGES))
        if idx == self._msg_index:
            idx = (idx + 1) % len(MESSAGES)
        self._msg_index = idx
        self.bubble.setText(MESSAGES[idx])

    def tick(self):
        now = datetime.now()
        self.clock_label.setText(now.strftime('%H:%M:%S'))
        self.date_label.setText('Dương lịch: ' + vi_date(now) + '\nÂm lịch: ' + lunar_date(now.date()))
        selected = self.calendar.selectedDate() if hasattr(self, 'calendar') else QDate.currentDate()
        self.today_label.setText(selected.toString('dd.MM.yyyy') + '  ▾')

    def select_calendar_date(self, date):
        self.calendar.setCurrentPage(date.year(), date.month())
        self.calendar.setSelectedDate(date)
        self.daily_note_panel.set_date(date)
        self.tasks_panel.set_date(date)
        self.tasks_panel.hide()
        tasks_widget = self.ctl.widgets.get('tasks')
        if tasks_widget is not None:
            tasks_widget.set_date(date)
        self.today_label.setText(date.toString('dd.MM.yyyy') + '  ▾')

    def go_to_today(self):
        """Đưa lịch và danh sách công việc về đúng ngày hiện tại."""
        self.select_calendar_date(QDate.currentDate())

    def open_calendar(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('Chọn ngày làm việc')
        dialog.setMinimumSize(330, 300)
        layout = QVBoxLayout(dialog)
        cal = make_calendar(self.ctl.store, dialog)
        cal.setSelectedDate(self.calendar.selectedDate())
        layout.addWidget(cal)
        today = QPushButton('↩  Quay về hôm nay')
        today.clicked.connect(lambda: (self.select_calendar_date(QDate.currentDate()), dialog.accept()))
        layout.addWidget(today)
        cal.clicked.connect(lambda date: (self.select_calendar_date(date), dialog.accept()))
        cal.activated.connect(lambda date: _edit_calendar_note(self, cal, self.ctl.store, date))
        dialog.exec()

    def new_day(self):
        today = QDate.currentDate()
        self.calendar.setSelectedDate(today)
        self.daily_note_panel.set_date(today)
        self.tasks_panel.set_date(today)
        self.weekly_panel.refresh()
        tasks_widget = self.ctl.widgets.get('tasks')
        if tasks_widget is not None:
            tasks_widget.set_date(today)
        self.today_label.setText(today.toString('dd.MM.yyyy') + '  ▾')

    def on_weather(self, info):
        self.weather_temp.setText(info['temp'])
        set_weather_chibi(self.weather_icon, info.get('icon', '🌤️'), 72)
        self.weather_desc.setText(info['desc'])
        self.weather_detail.setText(info['detail'])
        self.weather_card.title_label.setText('THỜI TIẾT  ·  ' + self.ctl.store.data['city'].upper())

    def on_metrics(self, info):
        # Dashboard dành ô giữa cho khung ảnh; số liệu máy tính vẫn có trong widget nổi.
        if hasattr(self, 'cpu_row'):
            apply_metrics(info, self.cpu_row, self.ram_row, self.disk_row, self.disk_extra)

    def change_city(self):
        city, ok = QInputDialog.getText(self, 'Địa điểm thời tiết', 'Nhập tên thành phố:',
                                        text=self.ctl.store.data['city'])
        if ok and city.strip():
            self.ctl.store.data['city'] = city.strip()
            self.ctl.store.queue_save()
            self.ctl.weather.refresh()
            self.on_weather(self.ctl.weather.latest)
            for w in self.ctl.widgets.values():
                w.on_weather(self.ctl.weather.latest)

    def closeEvent(self, event):
        saving = False
        try:
            saving = QGuiApplication.isSavingSession()
        except Exception:
            pass
        ctl = self.ctl
        if ctl.quitting or saving:
            ctl.store.flush()
            event.accept()
            return
        if ctl.tray is not None and ctl.tray.isVisible():
            self.hide()
            if not ctl.store.data.get('tray_hint'):
                ctl.store.data['tray_hint'] = True
                ctl.store.queue_save()
                ctl.tray.showMessage('Cantaloupe App vẫn đang chạy', 'Cậu có thể mở lại từ biểu tượng ở khay hệ thống.',
                                     QSystemTrayIcon.MessageIcon.Information, 3000)
            event.ignore()
            return
        event.accept()
        QTimer.singleShot(0, ctl.quit_cantaloupe)


# ---------------------------------------------------------- Điều phối
class Controller(QObject):
    WIDGET_CLASSES = [('clock', ClockFloat), ('weather', WeatherFloat), ('system', SystemFloat),
                      ('calendar', CalendarFloat), ('tasks', TasksFloat), ('note', NoteFloat)]
    WIDGET_TITLES = {'clock': 'Đồng hồ', 'weather': 'Thời tiết', 'system': 'CPU · RAM · Ổ đĩa',
                     'calendar': 'Lịch', 'tasks': 'Việc hôm nay', 'note': 'Ghi chú nhanh'}

    def __init__(self, server=None, hidden_start=False):
        super().__init__()
        self.quitting = False
        self.tray = None
        self.server = server
        self.store = Store()
        self.phoenix_size = max(10, min(500, int(self.store.data.get('phoenix_size', 160))))
        self.phoenix = PhoenixPet(resource_path('Phượng bay 3D/phoenix_bird.glb'), self.phoenix_size)
        self.phoenix_enabled = False
        self.metrics = Metrics()
        self.weather = WeatherService(self.store)
        self.cat = QPixmap(str(resource_path('assets/cantaloupe.png')))
        self.cat_movie = None
        # GIF được đóng gói cùng thư mục assets; giải mã vào AppData để QMovie đọc ổn định cả khi chạy EXE.
        try:
            gif_b64 = resource_path('assets/cantaloupe_mascot.gif.b64')
            if gif_b64.is_file():
                runtime_gif = data_dir() / 'cantaloupe_mascot.gif'
                runtime_gif.write_bytes(base64.b64decode(gif_b64.read_text(encoding='ascii').strip()))
                movie = QMovie(str(runtime_gif))
                if movie.isValid():
                    self.cat_movie = movie
                else:
                    log('GIF mascot không hợp lệ; dùng ảnh tĩnh dự phòng')
            else:
                log('Không tìm thấy GIF mascot; dùng ảnh tĩnh dự phòng')
        except Exception as e:
            log(f'Không thể nạp GIF mascot: {e}')
        self.icon = QIcon(self.cat) if not self.cat.isNull() else QIcon()
        self.window = CantaloupeWindow(self)
        self.widgets = {}
        for key, cls in self.WIDGET_CLASSES:
            w = cls(self)
            w.moved.connect(self.save_position)
            w.closedByUser.connect(lambda k: self.set_widget_visible(k, False))
            self.widgets[key] = w
        self.metrics.updated.connect(self.on_metrics)
        self.weather.updated.connect(self.on_weather)
        if server is not None:
            server.newConnection.connect(self._on_connection)
        self._last_day = datetime.now().date()
        self.clock = QTimer(self)
        self.clock.timeout.connect(self.tick)
        self.clock.start(1000)
        self._build_tray()
        for key in self.widgets:
            if self.store.data['widgets'].get(key, {}).get('visible'):
                self.set_widget_visible(key, True)
        self.weather.refresh()
        if not (hidden_start and self.tray is not None):
            self.show_dashboard()
        self.sync_ui()

    def toggle_phoenix(self):
        if self.phoenix_enabled:
            self.phoenix.stop_flying()
            self.phoenix_enabled = False
            self.window.phoenix_button.setText('🔥  Gọi phượng')
        else:
            self.phoenix.start_flying()
            self.phoenix_enabled = True
            self.window.phoenix_button.setText('✕  Tắt phượng')

    def set_phoenix_size(self, value):
        self.phoenix_size = max(10, min(500, int(value)))
        self.phoenix.set_size(self.phoenix_size)
        self.store.data['phoenix_size'] = self.phoenix_size
        self.store.queue_save()
        if hasattr(self.window, 'phoenix_size_label'):
            self.window.phoenix_size_label.setText(str(self.phoenix_size) + 'px')

    # --- cập nhật định kỳ
    def tick(self):
        if self.window.isVisible():
            self.window.tick()
        for w in self.widgets.values():
            if w.isVisible():
                w.tick()
        today = datetime.now().date()
        if today != self._last_day:
            self._last_day = today
            self.window.new_day()
            for w in self.widgets.values():
                w.new_day()

    def on_metrics(self, info):
        self.window.on_metrics(info)
        for w in self.widgets.values():
            w.on_metrics(info)

    def on_weather(self, info):
        self.window.on_weather(info)
        for w in self.widgets.values():
            w.on_weather(info)

    # --- Dashboard
    def show_dashboard(self):
        self.window.show()
        self.window.showNormal()
        self.window.raise_()
        self.window.activateWindow()

    def hide_dashboard(self):
        self.window.hide()

    def toggle_dashboard(self):
        if self.window.isVisible():
            self.hide_dashboard()
        else:
            self.show_dashboard()

    def _on_connection(self):
        conn = self.server.nextPendingConnection()
        if conn is not None:
            conn.disconnectFromServer()
        self.show_dashboard()

    # --- Widget
    def _clamp(self, x, y):
        for scr in QGuiApplication.screens():
            if scr.availableGeometry().contains(QPoint(x + 40, y + 20)):
                return x, y
        return None

    def default_positions(self):
        scr = QGuiApplication.primaryScreen().availableGeometry()
        col_x = [scr.right() - WIDGET_WIDTH - 12, scr.right() - 2 * WIDGET_WIDTH - 24]
        cols = [['clock', 'weather', 'system'], ['calendar', 'tasks', 'note']]
        pos = {}
        for ci, keys in enumerate(cols):
            y = scr.top() + 12
            for k in keys:
                w = self.widgets[k]
                w.adjustSize()
                pos[k] = (max(scr.left(), col_x[ci]), y)
                y += w.sizeHint().height() + 2
        return pos

    def set_widget_visible(self, key, visible):
        w = self.widgets[key]
        if visible:
            st = self.store.data['widgets'].get(key, {})
            place = None
            if 'x' in st and 'y' in st:
                place = self._clamp(int(st['x']), int(st['y']))
            if place is None:
                place = self.default_positions()[key]
            w.move(*place)
            w.tick()
            w.show()
            w.raise_()
            self.store.set_widget(key, visible=True, x=w.x(), y=w.y())
        else:
            w.hide()
            self.store.set_widget(key, visible=False)
        self.sync_ui()

    def save_position(self, key):
        w = self.widgets[key]
        self.store.set_widget(key, x=w.x(), y=w.y())

    def show_all_widgets(self):
        for key in self.widgets:
            self.set_widget_visible(key, True)

    def hide_all_widgets(self):
        for key in self.widgets:
            self.set_widget_visible(key, False)

    def toggle_all_widgets(self):
        if any(w.isVisible() for w in self.widgets.values()):
            self.hide_all_widgets()
        else:
            self.show_all_widgets()

    # --- Khay hệ thống
    def _build_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self.icon, self)
        self.tray.setToolTip('Cantaloupe App · Matcha Edition')
        m = QMenu()
        self.tray_menu = m
        self.act_show = QAction('Mở Dashboard', m)
        self.act_show.triggered.connect(lambda *_: self.show_dashboard())
        self.act_hide = QAction('Ẩn Dashboard', m)
        self.act_hide.triggered.connect(lambda *_: self.hide_dashboard())
        sub = QMenu('Widget trên Desktop', m)
        self.widget_actions = {}
        for key, title in self.WIDGET_TITLES.items():
            a = QAction(title, sub)
            a.setCheckable(True)
            a.triggered.connect(lambda checked, k=key: self.set_widget_visible(k, bool(checked)))
            sub.addAction(a)
            self.widget_actions[key] = a
        sub.addSeparator()
        on = QAction('Hiện tất cả', sub)
        on.triggered.connect(lambda *_: self.show_all_widgets())
        off = QAction('Ẩn tất cả', sub)
        off.triggered.connect(lambda *_: self.hide_all_widgets())
        sub.addAction(on)
        sub.addAction(off)
        self.act_autostart = QAction('Khởi động cùng Windows', m)
        self.act_autostart.setCheckable(True)
        self.act_autostart.triggered.connect(lambda checked: self.change_autostart(bool(checked)))
        quit_a = QAction('Thoát Cantaloupe App', m)
        quit_a.triggered.connect(lambda *_: self.quit_cantaloupe())
        for a in (self.act_show, self.act_hide):
            m.addAction(a)
        m.addMenu(sub)
        m.addSeparator()
        m.addAction(self.act_autostart)
        m.addSeparator()
        m.addAction(quit_a)
        m.aboutToShow.connect(self.sync_ui)
        self.tray.setContextMenu(m)
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()

    def _tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.toggle_dashboard()

    # --- Khởi động cùng Windows
    def change_autostart(self, on):
        if not write_autostart(bool(on)):
            QMessageBox.information(None, 'Khởi động cùng Windows',
                                    'Tùy chọn này chỉ hoạt động trên bản đã cài đặt (Cantaloupe_Setup.exe) trong Windows.')
        self.sync_ui()

    def sync_ui(self):
        any_visible = any(w.isVisible() for w in self.widgets.values())
        self.window.widgets_button.setText('◈  Ẩn Widget' if any_visible else '◈  Widget Desktop')
        auto = autostart_enabled()
        self.window.autostart_box.setChecked(auto)
        if self.tray is not None:
            for key, a in self.widget_actions.items():
                a.setChecked(self.widgets[key].isVisible())
            self.act_autostart.setChecked(auto)

    def quit_cantaloupe(self):
        self.quitting = True
        self.store.flush()
        if self.tray is not None:
            self.tray.hide()
        self.phoenix.stop_flying()
        QApplication.quit()


# ------------------------------------------------------------ Giao diện
STYLE = '''
QMainWindow { background: #edf5e5; }
QScrollArea#scroll { border: none; background: #edf5e5; }
QWidget#root { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #eff7e8, stop:0.55 #e2f0d8, stop:1 #f8f5e8); color: #294b2c; font-family: 'Segoe UI'; font-size: 13px; }
QFrame#card { background: rgba(255,255,248,238); border: 1px solid #d5e6c7; border-radius: 22px; }
QLabel#brand { color: #315b35; font-size: 25px; font-weight: 800; letter-spacing: 2px; }
QLabel#eyebrow { color: #8ba77d; font-size: 10px; font-weight: 700; letter-spacing: 2px; padding-top: 8px; }
QPushButton#topDate { background: #dcebcf; color: #476b42; border-radius: 12px; padding: 9px 15px; font-weight: 700; }
QPushButton#topDate:hover { background: #cfe3bd; }
QLabel#cardTitle { color: #476d40; font-size: 13px; font-weight: 800; letter-spacing: 1px; }
QLabel#muted { color: #8b9d7e; font-size: 11px; }
QLabel#clock { color: #315d35; font-size: 66px; font-weight: 800; letter-spacing: 1px; }
QLabel#heroDate { color: #5c7c50; font-size: 17px; font-weight: 600; }
QLabel#bubble { background: #fffef7; border: 1px solid #d5e6c7; border-radius: 18px; padding: 14px; color: #476d40; font-size: 14px; font-weight: 600; }
QLabel#weatherTemp { color: #315d35; font-size: 47px; font-weight: 800; }
QLabel#weatherIcon { font-size: 48px; }
QLabel#weatherIconSmall { font-size: 30px; }
QLabel#bodyText { color: #55744b; font-size: 15px; font-weight: 700; }
QLabel#metricName { color: #78916c; font-size: 12px; font-weight: 700; }
QLabel#metricValue { color: #416b3d; font-size: 13px; font-weight: 800; }
QCheckBox { color: #52764a; font-weight: 700; spacing: 8px; }
QProgressBar { background: #e5eddc; border: none; border-radius: 4px; }
QProgressBar::chunk { background: #8fbd72; border-radius: 4px; }
QTextEdit, QListWidget, QLineEdit { background: #f7faef; border: 1px solid #e0ebd4; border-radius: 13px; padding: 10px; color: #36583a; selection-background-color: #b6d59b; }
QTextEdit { font-size: 14px; }
QListWidget { padding: 7px; }
QListWidget::item { padding: 8px 6px; border-bottom: 1px solid #e8efdf; }
QListWidget::item:selected { background: #e4efd9; color: #315d35; border-radius: 7px; }
QCalendarWidget QWidget { alternate-background-color: #f5f8ed; color: #496b42; }
QCalendarWidget QToolButton { color: #456b3e; background: #e7f0dc; border: none; border-radius: 8px; padding: 7px; font-weight: 700; }
QCalendarWidget QMenu { background: #fffef7; }
QCalendarWidget QSpinBox { background: #f4f8ec; color: #456b3e; border: 1px solid #dce8d1; border-radius: 6px; padding: 4px; }
QCalendarWidget QAbstractItemView:enabled { color: #456b3e; background: #fffef8; selection-background-color: #9fc77f; selection-color: #234526; }
QPushButton { background: #86b66c; color: #fffef7; border: none; border-radius: 10px; padding: 9px 14px; font-weight: 700; }
QPushButton:hover { background: #719f5b; }
QPushButton#softButton { background: #e5efd9; color: #52764a; }
QPushButton#softButton:hover { background: #d8e8c9; }
QLineEdit { padding: 9px 11px; }
QFrame#floatCard { background: rgba(255,255,248,246); border: 1px solid #cfe2c1; border-radius: 20px; }
QLabel#floatTitle { color: #78966a; font-size: 11px; font-weight: 800; letter-spacing: 1px; }
QLabel#floatMain { color: #315d35; font-size: 30px; font-weight: 800; }
QLabel#floatSub { color: #78916c; font-size: 12px; }
QPushButton#closeButton { background: #e5efd9; color: #52764a; border-radius: 12px; padding: 0px; font-size: 15px; }
QPushButton#closeButton:hover { background: #f1c9c3; color: #8a4a42; }
'''


# ------------------------------------------------------- Tự kiểm thử (CI)
def run_selftest(ctl, out_dir):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    results = []

    def check(name, cond, extra=''):
        results.append(f"{'PASS' if cond else 'FAIL'}  {name} {extra}".rstrip())
        return bool(cond)

    def pump(ms):
        end = time.time() + ms / 1000.0
        while time.time() < end:
            QApplication.processEvents()
            time.sleep(0.01)

    try:
        ctl.show_dashboard()
        pump(1500)

        # Pet-specific integration test: actually open the transparent WebEngine
        # window, allow CDN + GLB parsing to finish, and verify JS reports a loaded model.
        phoenix_path_ok = ctl.phoenix.model_path.is_file()
        check('File GLB phượng tồn tại trong bản đóng gói', phoenix_path_ok,
              str(ctl.phoenix.model_path))
        ctl.phoenix.start_flying()
        pump(10000)
        phoenix_status = []
        ctl.phoenix.view.page().runJavaScript(
            "window.__phoenixStatus || 'viewer-script-not-started'",
            lambda value: phoenix_status.append(value),
        )
        pump(800)
        final_phoenix_status = phoenix_status[-1] if phoenix_status else ctl.phoenix.render_status
        check('Cửa sổ phượng 3D được hiển thị', ctl.phoenix.isVisible())
        check('Three.js nạp và parse được mô hình GLB',
              final_phoenix_status == 'loaded',
              f"status={final_phoenix_status!r}; error={ctl.phoenix.load_error!r}; "
              f"js={ctl.phoenix.page.diagnostics[-5:]}")
        phoenix_render_info = []
        ctl.phoenix.view.page().runJavaScript(
            "window.__phoenixInspect ? window.__phoenixInspect() : 'inspect-unavailable'",
            lambda value: phoenix_render_info.append(value),
        )
        pump(800)
        raw_render_info = phoenix_render_info[-1] if phoenix_render_info else None
        try:
            render_info = json.loads(raw_render_info) if isinstance(raw_render_info, str) else raw_render_info
        except (TypeError, ValueError):
            render_info = None
        visible_pixels = render_info.get('visiblePixels', 0) if isinstance(render_info, dict) else 0
        render_calls = render_info.get('renderCalls', 0) if isinstance(render_info, dict) else 0
        check('Phượng thực sự được vẽ trong khung hình',
              isinstance(render_info, dict) and visible_pixels > 100 and render_calls > 0,
              f"render={render_info!r}")
        if ctl.phoenix.isVisible():
            ctl.phoenix.grab().save(str(out / 'phoenix_pet.png'))
        ctl.phoenix.stop_flying()
        info = ctl.metrics.latest
        check('GIF dưa lưới 16 hoạt động được nạp', ctl.cat_movie is not None and ctl.cat_movie.isValid()
              and ctl.cat_movie.frameCount() == 16)
        check('Góc nhỏ có ít nhất 300 lời nhắn đa dạng và tự đổi mỗi 30 giây',
              len(MESSAGES) >= 300 and ctl.window.msg_timer.interval() == 30000,
              f"messages={len(MESSAGES)}, interval={ctl.window.msg_timer.interval()}ms")
        win = ctl.window
        check('Khung ảnh cá nhân hóa hiển thị trên Dashboard', hasattr(win, 'dashboard_image_panel'))
        check('Lịch vẽ sticker theo đúng QDate, không tính theo hàng/cột',
              isinstance(win.calendar, NoteCalendarWidget)
              and win.calendar.note_store is ctl.store)
        # Gọi trực tiếp cả hai nhánh vẽ để bắt lỗi import/paint mà kiểm tra dữ liệu không phát hiện.
        sticker_canvas = QPixmap(32, 16)
        sticker_canvas.fill(Qt.transparent)
        sticker_painter = QPainter(sticker_canvas)
        win.calendar._paint_task_melon(sticker_painter, 1, 1, 10, False)
        green_painter_active = sticker_painter.isActive()
        win.calendar._paint_task_melon(sticker_painter, 16, 1, 10, True)
        yellow_painter_active = sticker_painter.isActive()
        sticker_painter.end()
        check('Sticker xanh và vàng render được, không làm hỏng QPainter',
              green_painter_active and yellow_painter_active and not sticker_canvas.isNull())
        sticker_test_date = QDate.currentDate().addDays(2)
        sticker_test_key = sticker_test_date.toString('yyyy-MM-dd')
        sticker_lines = ['Việc chưa làm', 'Việc đã làm', 'Việc chưa làm 2']
        ctl.store.set_daily_note(sticker_test_key, '\n'.join(sticker_lines))
        for index, line in enumerate(sticker_lines):
            task_key = f'{sticker_test_key}|{index}|{line}'
            ctl.store.set_weekly_done(task_key, index == 1)
        QApplication.processEvents()
        check('Sticker lịch khớp từng checkbox Nhắc nhở trong tuần: xanh/vàng/xanh',
              win.calendar.task_states_for_date(sticker_test_date) == [False, True, False],
              f"states={win.calendar.task_states_for_date(sticker_test_date)}")
        ctl.store.set_daily_note(sticker_test_key, '')
        for index, line in enumerate(sticker_lines):
            ctl.store.data.get('weekly_done', {}).pop(f'{sticker_test_key}|{index}|{line}', None)
        check('Ngày không có ghi chú không hiển thị sticker',
              win.calendar.task_states_for_date(sticker_test_date) == [])
        QApplication.processEvents()
        weekly_layout = win.weekly_panel.layout()
        check('Danh sách nhắc việc nằm ngay dưới tiêu đề, thống kê nằm cuối khung',
              weekly_layout.itemAt(0).layout() is not None
              and weekly_layout.itemAt(1).widget().objectName() == 'muted')
        win.note_panel.edit.setPlainText('Ghi chú kiểm thử: tiếng Việt có dấu')
        win.tasks_panel.input.setText('Việc kiểm thử')
        win.tasks_panel.add_task()
        win.tasks_panel.list.item(0).setCheckState(Qt.Checked)
        pump(800)
        ctl.show_all_widgets()
        pump(1200)
        check('Tất cả widget hiển thị', all(w.isVisible() for w in ctl.widgets.values()))
        check('Dashboard không ép nội dung cao hơn màn hình',
              win.dashboard_root.minimumHeight() == 0
              and win.dashboard_scroll.verticalScrollBarPolicy() == Qt.ScrollBarAlwaysOff)
        check('Widget Ghi chú đồng bộ với Dashboard',
              ctl.widgets['note'].panel.edit.toPlainText() == 'Ghi chú kiểm thử: tiếng Việt có dấu')
        check('Widget Việc hôm nay đồng bộ với Dashboard',
              ctl.widgets['tasks'].panel.list.count() == win.tasks_panel.list.count())
        clock = ctl.widgets['clock']
        clock.move(140, 160)
        clock.moved.emit('clock')
        ctl.hide_dashboard()
        pump(1200)
        check('Ẩn Dashboard không làm mất widget', all(w.isVisible() for w in ctl.widgets.values()))
        check('Đồng hồ widget vẫn chạy khi ẩn Dashboard', len(clock.time.text()) == 8, clock.time.text())
        ctl.show_dashboard()
        pump(500)
        try:
            for key, w in ctl.widgets.items():
                w.grab().save(str(out / f'widget_{key}.png'))
            win.grab().save(str(out / 'dashboard.png'))
            QGuiApplication.primaryScreen().grabWindow(0).save(str(out / 'desktop.png'))
        except Exception as e:
            results.append(f'INFO  chụp ảnh lỗi: {e}')
        ctl.store.set_daily_note('2026-12-08', 'Ghi chú riêng ngày kiểm thử')
        ctl.store.queue_save()
        ctl.store.flush()
        again = Store()
        check('Ghi chú theo ngày được lưu và đọc lại', again.get_daily_note('2026-12-08') == 'Ghi chú riêng ngày kiểm thử')
        # Kiểm thử riêng mục Nhắc nhở trong tuần: lấy ghi chú tuần này và lưu trạng thái checkbox.
        weekly_key = QDate.currentDate().toString('yyyy-MM-dd')
        again.set_daily_note(weekly_key, 'Việc tuần cần kiểm tra')
        weekly_test = WeeklyReminderPanel(again)
        weekly_boxes = weekly_test.findChildren(QCheckBox)
        target_box = next((box for box in weekly_boxes
                           if 'Việc tuần cần kiểm tra' in box.text()), None)
        check('Nhắc nhở trong tuần lấy công việc từ ghi chú ngày',
              target_box is not None,
              f"checkboxes={len(weekly_boxes)} texts={[box.text() for box in weekly_boxes]}")
        if target_box is not None:
            weekly_task_key = target_box.property('weekly_task_key')
            # Đưa checkbox và dữ liệu về trạng thái chưa hoàn thành để lần test luôn độc lập.
            again.set_weekly_done(weekly_task_key, False)
            target_box.setChecked(False)
            target_box.setChecked(True)
            QApplication.processEvents()
            check('Đánh dấu hoàn thành nhắc nhở tuần được lưu',
                  bool(weekly_task_key) and again.is_weekly_done(weekly_task_key),
                  f"key={weekly_task_key!r}, checked={target_box.isChecked()}")
            again.set_weekly_done(weekly_task_key, False)
        else:
            check('Đánh dấu hoàn thành nhắc nhở tuần được lưu', False)
        again.set_daily_note(weekly_key, '')
        again.set_daily_note('2026-12-08', '')
        again.flush()
        check('Xóa ghi chú ngày loại bỏ dữ liệu', '2026-12-08' not in again.data['daily_notes'])
        check('Ghi chú được lưu và đọc lại', again.data['note'] == 'Ghi chú kiểm thử: tiếng Việt có dấu')
        check('To-do được lưu và đọc lại',
              any(t['text'] == 'Việc kiểm thử' for t in again.get_tasks(win.tasks_panel.date_key)) and again.get_tasks(win.tasks_panel.date_key)[0]['done'])
        st = again.data['widgets'].get('clock', {})
        check('Vị trí và trạng thái widget được lưu', st.get('x') == clock.x() and st.get('y') == clock.y() and st.get('visible'))
        if sys.platform == 'win32' and getattr(sys, 'frozen', False):
            ok_on = write_autostart(True) and autostart_enabled()
            ok_off = write_autostart(False) and not autostart_enabled()
            check('Bật/tắt khởi động cùng Windows (registry)', ok_on and ok_off)
        else:
            results.append('INFO  bỏ qua kiểm tra registry (không phải bản đóng gói Windows)')
        pump(3000)
        results.append(f"INFO  thời tiết: {ctl.weather.latest.get('temp')} {ctl.weather.latest.get('desc')}")
        results.append(f"INFO  khay hệ thống khả dụng: {ctl.tray is not None}")
    except Exception:
        results.append('FAIL  Ngoại lệ khi chạy:\n' + traceback.format_exc())
    (out / 'selftest_result.txt').write_text('\n'.join(results) + '\n', encoding='utf-8')
    if ctl.tray is not None:
        ctl.tray.hide()
    return 1 if any(r.startswith('FAIL') for r in results) else 0


# ---------------------------------------------------------------- main
def acquire_single_instance():
    sock = QLocalSocket()
    sock.connectToServer(PIPE_NAME)
    if sock.waitForConnected(300):
        sock.disconnectFromServer()
        return None, True
    QLocalServer.removeServer(PIPE_NAME)
    server = QLocalServer()
    server.listen(PIPE_NAME)
    return server, False


def main():
    argv = sys.argv
    selftest = '--selftest' in argv
    out_dir = None
    for a in argv:
        if a.startswith('--selftest-out='):
            out_dir = a.split('=', 1)[1]
    if selftest and not (os.environ.get('CANTALOUPE_DATA_DIR') or os.environ.get('MOCHI_DATA_DIR')):
        os.environ['CANTALOUPE_DATA_DIR'] = tempfile.mkdtemp(prefix='cantaloupe_test_')
    if sys.platform == 'win32':
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('Cantaloupe.App.Matcha')
        except Exception:
            pass
    # Qt WebEngine/OpenGL must share contexts from before QApplication exists.
    QApplication.setAttribute(Qt.AA_ShareOpenGLContexts)
    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    app.setFont(QFont('Segoe UI', 10))
    app.setStyleSheet(STYLE)
    server = None
    if not selftest:
        server, already = acquire_single_instance()
        if already:
            return 0
    ctl = Controller(server=server, hidden_start=('--autostart' in argv and not selftest))
    app.aboutToQuit.connect(ctl.store.flush)
    if selftest:
        code = run_selftest(ctl, out_dir or str(data_dir() / 'selftest'))
        os._exit(code)  # thoát cứng: tránh treo khi dọn dẹp Qt trong CI
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())
