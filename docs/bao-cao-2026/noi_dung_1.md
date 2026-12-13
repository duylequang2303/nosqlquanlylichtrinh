#MỞ ĐẦU

##1. Lý do chọn đề tài

Mỗi ngày, một sinh viên phải theo dõi nhiều loại việc: lịch học trên trường, bài tập nhóm, hạn nộp báo cáo, cuộc hẹn cá nhân và cả những việc nhỏ như mua đồ hay gọi điện cho gia đình. Các công cụ ghi chú thông thường chỉ lưu lại nội dung mà không giúp người dùng nhìn thấy bức tranh tổng thể, cũng không nhắc lại đúng lúc. Khi số lượng công việc tăng lên, người dùng dễ quên, trễ hạn và mất thời gian tìm lại thông tin đã ghi ở đâu đó.

Các ứng dụng quản lý công việc phổ biến hiện nay thường gắn với một cơ sở dữ liệu quan hệ duy nhất. Cách làm đó phù hợp với dữ liệu có cấu trúc chặt chẽ, nhưng lại gặp khó khăn khi hệ thống cần đồng thời: lưu tài liệu linh hoạt, đọc nhanh dữ liệu ít thay đổi, ghi nhật ký với khối lượng lớn và truy vấn quan hệ nhiều bước. Bốn nhu cầu này có đặc điểm truy cập rất khác nhau, nếu dùng chung một mô hình dữ liệu thì một trong bốn phải chịu thiệt.

Đồ án chọn hướng tiếp cận cơ sở dữ liệu đa mô hình (polyglot persistence): dùng bốn hệ quản trị NoSQL, mỗi hệ đảm nhận đúng loại dữ liệu mà nó mạnh nhất, đặt sau một API thống nhất. Bên cạnh đó, đồ án tích hợp mô hình ngôn ngữ lớn để gợi ý công việc dựa trên sở thích và lịch sử của người dùng, biến dữ liệu đã lưu thành hành động cụ thể. Đây là lý do đề tài vừa có giá trị thực tiễn với người dùng cuối, vừa là bài toán kỹ thuật rõ ràng để so sánh các mô hình NoSQL.

##2. Mục tiêu của đồ án

Đồ án đặt ra bốn mục tiêu:

- Xây dựng một ứng dụng web hoàn chỉnh cho phép người dùng đăng ký, đăng nhập, quản lý sự kiện, ghi chú và nhận nhắc nhở.
- Thiết kế và hiện thực việc lưu trữ trên bốn hệ quản trị NoSQL, chỉ rõ mỗi hệ lưu dữ liệu gì, khoá và chỉ mục ra sao, vì sao chọn mô hình đó.
- Tích hợp dịch vụ AI để sinh gợi ý công việc có cấu trúc, người dùng có thể thêm thẳng gợi ý vào lịch.
- Kiểm thử hệ thống bằng bộ kịch bản API tự động và đánh giá kết quả theo từng tiêu chí: đúng chức năng, đúng nguồn dữ liệu, hiệu năng và tính nhất quán.

##3. Phạm vi

Hệ thống hướng tới người dùng cá nhân, chạy trên trình duyệt, dữ liệu của mỗi người được tách theo tài khoản. Phạm vi chức năng gồm: xác thực, sự kiện (tạo, sửa, xoá, hoàn thành, lặp lại), ghi chú gắn với sự kiện, nhắc nhở tự động, gợi ý bằng AI, thống kê hoạt động và điểm năng suất cá nhân.

Phạm vi kỹ thuật gồm bốn cơ sở dữ liệu MongoDB, Redis, Cassandra và Neo4j; backend Node.js/Express; frontend React. Hệ thống không bao gồm ứng dụng di động native, không gửi email hay tin nhắn thật, không có chức năng chia sẻ lịch giữa nhiều người và không xếp hạng công khai giữa các tài khoản. Chức năng gợi ý người dùng tương tự chỉ trả về tên đăng nhập và các nhãn chung của người khác, không trả về ghi chú hay chi tiết riêng tư của họ; tính năng gợi ý sự kiện theo đồ thị chỉ đối chiếu tiêu đề và nhãn chung giữa các sự kiện công khai trong tập dữ liệu.

##4. Đối tượng sử dụng

Người dùng chính là sinh viên và người đi làm cần một công cụ nhẹ, mở nhanh, không phụ thuộc tài khoản mạng xã hội hay nhà cung cấp bên thứ ba cho luồng xác thực và lưu trữ (chỉ chức năng gợi ý AI tuỳ chọn mới gửi ngữ cảnh tóm tắt tới dịch vụ mô hình bên ngoài). Người dùng đăng nhập bằng tài khoản nội bộ. Ngoài người dùng cuối, hệ thống còn có bộ lập lịch chạy nền với vai trò xử lý nhắc nhở đến hạn; đây là tác nhân hệ thống chứ không phải người dùng thật.

##5. Phương pháp thực hiện

Đồ án được thực hiện theo bốn bước. Bước một, khảo sát yêu cầu và đặc điểm truy cập của từng loại dữ liệu để chọn mô hình phù hợp. Bước hai, thiết kế kiến trúc, lược đồ và hợp đồng API. Bước ba, hiện thực backend, frontend và tích hợp AI, kiểm thử thủ công trên giao diện. Bước bốn, viết bộ kiểm thử API tự động, chạy trên dữ liệu thật, ghi lại kết quả và so sánh với kỳ vọng.

##6. Bố cục báo cáo

Báo cáo gồm sáu chương. Chương 1 trình bày lý do, mục tiêu và phạm vi. Chương 2 tóm tắt cơ sở lý thuyết về NoSQL và lựa chọn mô hình. Chương 3 phân tích thiết kế hệ thống: yêu cầu, kiến trúc, lược đồ bốn cơ sở dữ liệu và các luồng xử lý. Chương 4 trình bày hiện thực: công nghệ, cấu trúc mã nguồn, các điểm tích hợp và giao diện. Chương 5 báo cáo kiểm thử và đánh giá. Chương 6 kết luận và hướng phát triển. Phần phụ lục gồm hướng dẫn cài đặt, danh sách API, câu lệnh CQL/Cypher mẫu và tài liệu tham khảo.

#CHƯƠNG 1. TỔNG QUAN ĐỀ TÀI

##1.1. Bài toán quản lý lịch trình cá nhân

Một hệ thống quản lý lịch trình cá nhân phải trả lời bốn câu hỏi liên tục: việc gì sắp tới, việc gì đã xong, việc gì liên quan đến nhau, và nên làm gì tiếp theo. Bốn câu hỏi này tương ứng với bốn kiểu truy vấn khác nhau. Danh sách sự kiện theo tháng là truy vấn theo khoảng thời gian. Lịch sử hoạt động là truy vấn nối tiếp theo thời điểm. Ghi chú và nhãn là dữ liệu bán cấu trúc. Gợi ý là truy vấn quan hệ nhiều bước giữa người dùng, nhãn và sự kiện.

Nếu tất cả nằm trong một bảng quan hệ, mỗi truy vấn đều phải nối nhiều bảng, chỉ mục phình to và thao tác ghi nhật ký trở thành điểm nghẽn. Với dữ liệu cá nhân, số người dùng không lớn nhưng tần suất đọc và ghi lại cao, đặc biệt là nhật ký hoạt động. Vì vậy, việc chia dữ liệu theo mô hình phù hợp mang lại lợi ích rõ rệt về hiệu năng và độ đơn giản của mã nguồn.

##1.2. Yêu cầu thực tế đặt ra cho hệ thống

Từ khảo sát sử dụng thực tế, đồ án xác định các yêu cầu chính:

- Tạo sự kiện nhanh, chỉ cần tên và thời gian; các trường phụ như địa điểm, nhắc trước, nhãn để trong phần tuỳ chọn.
- Sự kiện có mức ưu tiên và trạng thái, phân biệt rõ việc đang làm, đã xong và quá hạn.
- Việc lặp lại theo ngày, theo tuần hoặc theo tháng; khi hoàn thành một lần thì lần kế tiếp được tạo tự động.
- Ghi chú gắn với sự kiện cụ thể, có ghim lên đầu danh sách.
- Nhắc nhở do hệ thống tự gửi, không phụ thuộc việc người dùng mở trình duyệt.
- Gợi ý công việc dựa trên sở thích, có thể thêm hàng loạt vào lịch.
- Trang hoạt động chỉ hiển thị dữ liệu của chính người dùng, không có bảng xếp hạng công khai.

##1.3. Khảo sát công cụ hiện có

Các ứng dụng lịch phổ biến mạnh về đồng bộ thiết bị nhưng yếu về gợi ý chủ động. Các ứng dụng ghi chú mạnh về soạn thảo nhưng không có khái niệm hạn chót và nhắc nhở theo mốc thời gian. Các ứng dụng quản lý công việc theo nhóm lại quá nặng với nhu cầu cá nhân. Khoảng trống mà đồ án hướng tới là một công cụ gọn, chạy cục bộ, dữ liệu tách riêng theo tài khoản, có khả năng gợi ý và nhắc nhở mà không cần thuê dịch vụ đám mây phức tạp.

Về mặt kỹ thuật, các sản phẩm thương mại thường che giấu cách lưu trữ. Đồ án thì ngược lại: mọi quyết định lưu trữ đều được ghi lại, có sơ đồ, có mã nguồn và có kiểm thử. Điều này phù hợp với mục tiêu học tập của một đồ án cơ sở dữ liệu NoSQL.

##1.4. Điểm mới của đồ án

Điểm mới thứ nhất là sử dụng bốn cơ sở dữ liệu NoSQL với bốn vai trò không chồng lấn, thay vì dùng một cơ sở dữ liệu cho tất cả. Điểm mới thứ hai là tích hợp mô hình ngôn ngữ lớn để sinh gợi ý có cấu trúc, kèm theo việc kiểm tra và chuẩn hoá dữ liệu trả về trước khi đưa vào lịch. Điểm mới thứ ba là cơ chế nhắc nhở có khoá phân tán trên Redis nhằm hạn chế gửi trùng khi chạy nhiều tiến trình: khoá Redis cấp bằng `SET lock:job:reminder-job <id> NX EX 25` (trả về id của tiến trình thành công), nhắc đến hạn được lấy ra qua một script Lua (vừa đọc vừa xóa hàng đợi), mỗi nhắc chỉ được claim bởi một tiến trình, và khoá luôn được giải phóng trong khối `finally`.

#CHƯƠNG 2. CƠ SỞ LÝ THUYẾT

##2.1. Cơ sở dữ liệu NoSQL

NoSQL là nhóm hệ quản trị cơ sở dữ liệu không dùng mô hình quan hệ và ngôn ngữ SQL làm trung tâm. Thay vì một lược đồ cố định, mỗi hệ NoSQL chọn một mô hình dữ liệu riêng: tài liệu, khoá–giá trị, họ cột hoặc đồ thị. Cách tiếp cận này đánh đổi tính nhất quán mạnh và khả năng nối bảng lấy khả năng mở rộng ngang, tốc độ đọc ghi và sự linh hoạt của lược đồ.

Cần lưu ý NoSQL không có nghĩa là "không có lược đồ". Lược đồ vẫn tồn tại, nhưng do ứng dụng kiểm soát thay vì cơ sở dữ liệu áp đặt. Với dữ liệu cá nhân, cách làm này phù hợp vì cấu trúc sự kiện có thể thay đổi theo thời gian mà không cần chạy migration trên toàn bộ dữ liệu.

##2.2. Định lý CAP và mô hình BASE

Định lý CAP phát biểu rằng khi xảy ra phân vùng mạng (Partition tolerance), một hệ phân tán phải đánh đổi giữa tính nhất quán (Consistency) và độ sẵn sàng (Availability). Vì phân vùng mạng là điều không thể tránh trong thực tế, các hệ thống thường chọn ưu tiên nhất quán (CP) hoặc sẵn sàng (AP) tuỳ loại thao tác.

Bốn hệ trong đồ án nằm ở các điểm khác nhau trên phổ này. MongoDB hướng tới nhất quán mạnh trong một replica set. Redis ưu tiên tốc độ và độ sẵn sàng, chấp nhận mất mát nhỏ khi sự cố nếu không bật ghi đĩa đồng bộ. Cassandra chọn sẵn sàng và chịu phân vùng, dùng nhất quán điều chỉnh được theo mức. Neo4j là hệ giao dịch, ưu tiên tính nhất quán của các quan hệ. Sự khác biệt này chính là lý do phải phân vai rõ ràng: dữ liệu nào cần đúng tuyệt đối thì giao cho hệ coi trọng nhất quán.

Mô hình BASE (Basically Available, Soft state, Eventually consistent) mô tả cách các hệ ưu tiên sẵn sàng vận hành: luôn sẵn sàng ở mức cơ bản, trạng thái có thể thay đổi theo thời gian và cuối cùng đạt trạng thái nhất quán cuối cùng (eventual consistency). Với nhật ký hoạt động và bộ đếm, nhất quán cuối cùng là đủ; với sự kiện và tài khoản thì cần đọc được dữ liệu vừa ghi.

##2.3. Bốn mô hình dữ liệu NoSQL

###2.3.1. Cơ sở dữ liệu tài liệu

Cơ sở dữ liệu tài liệu lưu dữ liệu dưới dạng tài liệu JSON hoặc BSON, mỗi tài liệu là một đơn vị độc lập và có thể lồng nhau. Truy vấn làm việc trên trường bên trong tài liệu, chỉ mục có thể đặt trên trường lồng. Mô hình này phù hợp khi thực thể có nhiều thuộc tính tuỳ chọn và khi cần đọc cả cụm dữ liệu trong một lần.

###2.3.2. Cơ sở dữ liệu khoá–giá trị

Mô hình khoá–giá trị ánh xạ một khoá duy nhất tới một giá trị. Hệ thống không hiểu cấu trúc bên trong giá trị, mọi thao tác đều qua khoá. Nhờ vậy thời gian truy cập gần như không đổi và rất dễ mở rộng. Ngoài lưu trữ, các hệ này còn cung cấp cấu trúc phụ như tập hợp có thứ tự, bộ đếm, thời gian sống của khoá, rất tiện cho bộ nhớ đệm, phiên đăng nhập và hàng đợi.

###2.3.3. Cơ sở dữ liệu họ cột

Cơ sở dữ liệu họ cột lưu dữ liệu theo bảng nhưng khác mô hình quan hệ ở chỗ: khoá phân vùng quyết định dữ liệu nằm trên nút nào, khoá sắp xếp quyết định thứ tự trong phân vùng. Mọi truy vấn hiệu quả đều phải đi qua khoá phân vùng. Đổi lại, hệ có thể ghi với lưu lượng lớn, tuyến tính theo số nút, và dữ liệu được phân bố đều.

###2.3.4. Cơ sở dữ liệu đồ thị

Cơ sở dữ liệu đồ thị lưu thực thể dưới dạng nút và mối quan hệ dưới dạng cạnh có hướng, có nhãn và có thuộc tính. Truy vấn được thực hiện bằng cách đi theo cạnh, nên chi phí tỉ lệ với số cạnh đã đi chứ không phụ thuộc toàn bộ bảng. Mô hình này phù hợp với dữ liệu mà câu hỏi chính là "cái gì liên quan đến cái gì", ví dụ gợi ý theo sở thích.

##2.4. Kiến trúc đa mô hình (polyglot persistence)

Polyglot persistence là việc dùng nhiều hệ lưu trữ trong cùng một hệ thống, mỗi hệ cho một loại dữ liệu. Lợi ích là mỗi truy vấn chạy trên mô hình tự nhiên nhất của nó, hiệu năng và độ rõ ràng của mã đều tăng. Cái giá phải trả là vận hành phức tạp hơn, cần quản lý nhiều kết nối, nhiều bản sao lưu và phải chấp nhận rằng dữ liệu giữa các hệ không nhất quán tức thời.

Để kiểm soát cái giá đó, đồ án đặt ra ba nguyên tắc. Thứ nhất, mỗi loại dữ liệu chỉ có một nguồn sự thật (source of truth), các nơi khác chỉ là bản sao hoặc chỉ mục. Thứ hai, backend là nơi duy nhất được phép nói chuyện với cả bốn hệ; frontend không bao giờ truy cập trực tiếp. Thứ ba, khi một thao tác ảnh hưởng nhiều hệ, thứ tự ghi được cố định và lỗi ở hệ phụ không làm hỏng giao dịch chính.

##2.5. Vai trò của từng hệ trong đồ án

Bảng 2.1 tóm tắt vai trò và lý do lựa chọn của bốn hệ.

!TAB Bảng 2.1. Vai trò của bốn hệ quản trị trong đồ án
| Hệ quản trị | Mô hình | Dữ liệu đảm nhận | Lý do lựa chọn |
| MongoDB | Tài liệu | Tài khoản, sự kiện, ghi chú | Nhiều trường tuỳ chọn, cần truy vấn theo khoảng thời gian và cập nhật từng phần |
| Redis | Khoá–giá trị | Phiên đăng nhập, bộ nhớ đệm, điểm, hàng đợi nhắc nhở | Đọc ghi rất nhanh, có thời gian sống và tập hợp có thứ tự |
| Cassandra | Họ cột | Nhật ký hoạt động, thống kê theo ngày | Ghi nối tiếp khối lượng lớn, truy vấn theo người dùng và thời gian |
| Neo4j | Đồ thị | Quan hệ người dùng – nhãn – sự kiện | Truy vấn gợi ý nhiều bước, tìm người dùng tương tự |

##2.6. Tiêu chí lựa chọn mô hình

Việc phân vai không dựa trên cảm tính mà dựa trên bốn tiêu chí: kiểu truy vấn chủ đạo, tần suất đọc so với ghi, yêu cầu nhất quán và khả năng thay đổi cấu trúc. Bảng 2.2 đối chiếu các tiêu chí này với từng loại dữ liệu.

!TAB Bảng 2.2. Tiêu chí lựa chọn mô hình cho từng loại dữ liệu
| Loại dữ liệu | Truy vấn chủ đạo | Đọc/Ghi | Nhất quán | Thay đổi cấu trúc |
| Sự kiện | Theo khoảng thời gian, theo trạng thái | Đọc nhiều | Cần đọc được ngay | Thường xuyên |
| Nhật ký | Theo người dùng, theo ngày | Ghi nhiều | Chấp nhận trễ | Ít |
| Phiên, cache | Theo khoá | Đọc rất nhiều | Chấp nhận trễ ngắn | Không |
| Quan hệ sở thích | Nhiều bước | Đọc vừa | Cần đúng | Vừa |

#CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

##3.1. Yêu cầu chức năng

Bảng 3.1 liệt kê các yêu cầu chức năng ở mức người dùng, kèm mức ưu tiên.

!TAB Bảng 3.1. Danh sách yêu cầu chức năng
| Mã | Chức năng | Mô tả | Ưu tiên |
| FR-01 | Đăng ký | Tạo tài khoản mới với tên đăng nhập duy nhất | Cao |
| FR-02 | Đăng nhập | Xác thực bằng mật khẩu, nhận token | Cao |
| FR-03 | Đăng xuất | Huỷ phiên trên Redis và xoá token phía client | Cao |
| FR-04 | Xem lịch trình | Liệt kê sự kiện theo tháng, lọc theo trạng thái | Cao |
| FR-05 | Tạo sự kiện | Nhập tên, thời gian, ưu tiên, nhắc trước, nhãn | Cao |
| FR-06 | Sửa sự kiện | Cập nhật các trường cho phép | Cao |
| FR-07 | Xoá sự kiện | Xoá sau khi người dùng xác nhận | Cao |
| FR-08 | Hoàn thành sự kiện | Đổi trạng thái, cộng điểm một lần | Cao |
| FR-09 | Lặp lại | Tự tạo lần kế tiếp theo ngày, tuần hoặc tháng | Trung bình |
| FR-10 | Ghi chú | Tạo, sửa, xoá, ghim ghi chú gắn sự kiện | Trung bình |
| FR-11 | Nhắc nhở | Tự gửi nhắc trước giờ bắt đầu | Cao |
| FR-12 | Gợi ý bằng AI | Sinh danh sách việc làm kèm lý do và nhãn | Cao |
| FR-13 | Thêm gợi ý vào lịch | Thêm một hoặc toàn bộ gợi ý | Cao |
| FR-14 | Khai báo sở thích | Gán nhãn sở thích cho người dùng | Trung bình |
| FR-15 | Xem hoạt động | Điểm, số việc hôm nay, lịch sử 15 mục | Trung bình |
| FR-16 | Quên mật khẩu | Sinh mã OTP ngắn hạn | Thấp |

##3.2. Yêu cầu phi chức năng

!TAB Bảng 3.2. Danh sách yêu cầu phi chức năng
| Mã | Yêu cầu | Tiêu chí đo |
| NFR-01 | Hiệu năng đọc | Danh sách sự kiện trả về dưới 300 ms khi đã có bộ nhớ đệm |
| NFR-02 | Hiệu năng gợi ý | Một yêu cầu AI hoàn tất dưới 30 giây (ngưỡng timeout), thực tế đạt 2–3 giây |
| NFR-03 | Bảo mật | Mật khẩu băm bằng bcrypt, API riêng tư yêu cầu JWT |
| NFR-04 | Cô lập dữ liệu | Mọi truy vấn đều lọc theo mã người dùng từ token |
| NFR-05 | Tin cậy | Nhắc nhở không gửi trùng khi có nhiều tiến trình |
| NFR-06 | Khả dụng | Lỗi AI không làm hỏng các chức năng khác |
| NFR-07 | Dễ dùng | Thao tác tạo sự kiện không quá ba trường bắt buộc |
| NFR-08 | Bảo trì | Tách lớp route, service, model rõ ràng |

##3.3. Tác nhân và ca sử dụng

Hệ thống có hai tác nhân: người dùng đã đăng nhập và bộ lập lịch chạy nền. Người dùng thực hiện các ca sử dụng về tài khoản, sự kiện, ghi chú, gợi ý và thống kê. Bộ lập lịch thực hiện ca gửi nhắc nhở theo phút. Hình 3.1 mô tả các ca sử dụng chính.

!FIG hinh/hinh_02_usecase.png | Hình 3.1. Biểu đồ ca sử dụng tổng quát

!TAB Bảng 3.3. Danh sách ca sử dụng chính
| Mã | Ca sử dụng | Tác nhân | Kết quả |
| UC-01 | Đăng nhập | Người dùng | Nhận token, vào ứng dụng |
| UC-02 | Quản lý sự kiện | Người dùng | Danh sách sự kiện đúng tháng |
| UC-03 | Hoàn thành sự kiện | Người dùng | Trạng thái đổi, điểm tăng một lần |
| UC-04 | Quản lý ghi chú | Người dùng | Ghi chú gắn sự kiện, ghim được |
| UC-05 | Nhận gợi ý | Người dùng | Danh sách việc làm có lý do |
| UC-06 | Xem hoạt động | Người dùng | Điểm và lịch sử cá nhân |
| UC-07 | Gửi nhắc nhở | Bộ lập lịch | Nhật ký nhắc nhở, không trùng |

##3.4. Kiến trúc tổng thể

Hệ thống chia làm ba tầng. Tầng trình bày là ứng dụng React chạy trên trình duyệt, chịu trách nhiệm hiển thị và tương tác. Tầng nghiệp vụ là API Express, xác thực, kiểm tra dữ liệu và điều phối bốn cơ sở dữ liệu. Tầng lưu trữ gồm bốn hệ quản trị độc lập. Ngoài ra có hai thành phần chạy nền: bộ lập lịch nhắc nhở và dịch vụ AI bên ngoài.

!FIG hinh/hinh_01_kien_truc.png | Hình 3.2. Kiến trúc tổng thể của hệ thống

Nguyên tắc thiết kế là backend là nơi duy nhất biết cả bốn cơ sở dữ liệu. Frontend chỉ gọi REST API qua HTTP trong mạng nội bộ (HTTPS được cấu hình ở lớp reverse proxy khi triển khai), không giữ thông tin kết nối. Cách ly này giúp thay đổi cơ sở dữ liệu mà không sửa giao diện, đồng thời tập trung kiểm tra quyền truy cập tại một chỗ.

!FIG hinh/hinh_03_thanh_phan.png | Hình 3.3. Sơ đồ thành phần và phụ thuộc giữa các mô-đun

##3.5. Thiết kế lưu trữ MongoDB

MongoDB lưu ba bộ sưu tập: `users` (tài khoản với `_id`, `username`, `email`, `passwordHash`, `fullName`, `avatarUrl`, `timezone`, `settings`, `tags`, `createdAt`, `updatedAt`), `events` (sự kiện) và `notes` (ghi chú). Mỗi bộ sưu tập có chỉ mục riêng phục vụ truy vấn chính. Bảng 3.4 mô tả cấu trúc tài liệu sự kiện; trong đó một số trường tuỳ chọn mở rộng như `categoryId`, `checklist`, `attachments` (ở `events`) và `mood`, `images` (ở `notes`) được khai báo sẵn trong lược đồ Mongoose để minh hoạ khả năng mở rộng tài liệu linh hoạt và giữ dự phòng cho phát triển sau.

!TAB Bảng 3.4. Cấu trúc tài liệu sự kiện trong MongoDB
| Trường | Kiểu | Bắt buộc | Ghi chú |
| _id | ObjectId | Có | Khoá chính |
| userId | String | Có | Chủ sở hữu, luôn lấy từ token |
| title | String | Có | Tên việc |
| description | String | Không | Mô tả ngắn, mặc định rỗng |
| location | String | Không | Địa điểm |
| startAt | Date | Có | Thời điểm bắt đầu |
| endAt | Date | Có | Thời điểm kết thúc |
| allDay | Boolean | Không | Sự kiện cả ngày |
| categoryId | String | Không | Mã nhóm, có chỉ mục |
| tags | [String] | Không | Nhãn sở thích |
| priority | String | Có | high, medium, low; mặc định medium |
| status | String | Có | pending, done, cancelled; mặc định pending |
| recurrence.rule | String | Không | none, daily, weekly, monthly |
| recurrence.until | Date | Không | Mốc kết thúc lặp |
| reminders[] | Mảng tài liệu con | Không | minutesBefore, channel, sent, sentAt |
| checklist[] | Mảng tài liệu con | Không | text, done |
| attachments | [String] | Không | Đường dẫn tệp đính kèm |
| createdAt, updatedAt | Date | Có | Do mongoose tự sinh |

Ghi chú có các trường title, content, eventId (có thể rỗng), pinned và userId. Trường eventId là tham chiếu mềm: khi sự kiện bị xoá, ghi chú vẫn tồn tại nhưng giao diện bỏ liên kết. Cách làm này tránh xoá dây chuyền ngoài ý muốn.

!TAB Bảng 3.5. Cấu trúc tài liệu ghi chú
| Trường | Kiểu | Bắt buộc | Ghi chú |
| _id | ObjectId | Có | Khoá chính |
| userId | String | Có | Chủ sở hữu |
| title | String | Không | Tiêu đề, mặc định rỗng |
| content | String | Không | Nội dung |
| mood | String | Không | Cảm xúc khi ghi |
| tags | [String] | Không | Nhãn, có chỉ mục |
| eventId | String | Không | Sự kiện được gắn, tham chiếu mềm |
| pinned | Boolean | Có | Ghim lên đầu danh sách |
| images | [String] | Không | Đường dẫn ảnh |
| createdAt, updatedAt | Date | Có | Do mongoose tự sinh |

Các chỉ mục được đặt theo nhu cầu truy vấn và ràng buộc duy nhất (trong đó một số chỉ mục đơn được Mongoose tạo theo khai báo `index: true` bên cạnh chỉ mục ghép `userId + startAt`). Bảng 3.6 liệt kê các chỉ mục và mục đích.

!TAB Bảng 3.6. Chỉ mục MongoDB và mục đích
| Bộ sưu tập | Chỉ mục | Mục đích |
| users | username (unique), email (unique) | Chặn trùng tên đăng nhập và email khi đăng ký |
| events | userId, startAt, categoryId | Chỉ mục đơn phục vụ lọc nhanh theo từng trường |
| events | userId + startAt | Lọc theo khoảng thời gian của một người dùng |
| events | title + description (text) | Tìm kiếm toàn văn sự kiện |
| events | tags | Lọc sự kiện theo nhãn |
| notes | userId, eventId, tags | Lọc ghi chú theo chủ sở hữu, sự kiện gắn kèm và nhãn |
| notes | title + content (text) | Tìm kiếm toàn văn ghi chú |

##3.6. Thiết kế lưu trữ Redis

Redis đảm nhận bốn nhóm khoá: phiên đăng nhập, bộ nhớ đệm danh sách sự kiện, điểm năng suất và hàng đợi nhắc nhở. Mỗi nhóm có thời gian sống phù hợp để tránh dữ liệu cũ tồn tại mãi.

!TAB Bảng 3.7. Các khoá Redis và thời gian sống
| Khoá | Kiểu | Nội dung | TTL |
| session:{token} | String | Mã người dùng | 1 ngày |
| otp:{email} | String | Mã OTP quên mật khẩu | 5 phút |
| cache:events:{userId} | String (JSON) | Danh sách sự kiện của một người | 120 giây |
| leaderboard:productivity | Sorted set | Điểm năng suất theo userId | Không |
| reminders:due | Sorted set | reminderId, điểm là thời điểm nhắc (ms) | Không |
| reminder:payload:{id} | String (JSON) | Nội dung nhắc để cron đọc | 7 ngày |
| lock:job:reminder-job | String | Khoá phân tán của bộ lập lịch | 25 giây |

Bộ nhớ đệm danh sách sự kiện là điểm đáng chú ý. Khoá chỉ gồm mã người dùng, không gồm tháng, nên hai người dùng khác nhau không bao giờ dùng chung bộ nhớ đệm và mọi lần đọc danh sách của một người đều dùng cùng một khoá. Khi có thao tác tạo, sửa, xoá hoặc hoàn thành, backend xoá khoá đó thay vì cập nhật từng phần, tránh sai lệch do nhiều bản ghi. TTL là 120 giây: đủ ngắn để dữ liệu vừa tạo không bị che quá lâu, đủ dài để các lần đọc liên tiếp trong một phiên làm việc vẫn trúng bộ nhớ đệm.

##3.7. Thiết kế lưu trữ Cassandra

Cassandra lưu bốn bảng nhật ký, mỗi bảng phục vụ một truy vấn riêng. Bảng chính `activity_logs` đọc theo cặp (user_id, year_month): khoá phân vùng là cặp này, khoá sắp xếp là `event_time` giảm dần rồi `action`, nên lịch sử một tháng của một người được lấy trong đúng một phân vùng và bản ghi mới nhất đứng trước. Khi cần lọc theo loại hành động, hệ thống đọc bảng phụ `activity_by_action` có khoá phân vùng (user_id, action) thay vì quét bảng chính rồi lọc trong Node.js. Số lượng theo ngày đọc từ bảng đếm `daily_activity_stats`, còn lịch sử đăng nhập nằm ở `login_logs`.

!TAB Bảng 3.8. Các bảng Cassandra
| Bảng | Khoá phân vùng | Khoá sắp xếp | Cột còn lại |
| activity_logs | user_id, year_month | event_time (DESC), action | target_id, metadata |
| activity_by_action | user_id, action | year_month, event_time (DESC) | target_id, metadata |
| daily_activity_stats | user_id | day, action | total (counter) |
| login_logs | user_id | login_date, event_time (DESC) | ip, device, success |

Hình 3.4 minh hoạ cách dữ liệu được phân bố và cách truy vấn đi đúng phân vùng.

!FIG hinh/hinh_07_cassandra_khoa.png | Hình 3.4. Phân vùng và khoá truy vấn của Cassandra

Việc chọn `(user_id, year_month)` làm khoá phân vùng cho `activity_logs` giúp chặn kích thước phân vùng theo từng tháng; với quy mô đồ án, một tháng hoạt động chỉ vài trăm dòng nên rất gọn. Với `activity_by_action`, khoá phân vùng `(user_id, action)` gom nhật ký theo loại hành động và sắp xếp theo `year_month DESC, event_time DESC` để lọc nhanh. Còn `daily_activity_stats` và `login_logs` dùng `user_id` làm khoá phân vùng vì `daily_activity_stats` chỉ lưu một dòng đếm cho mỗi cặp `(day, action)`, còn các bảng nhật ký (`activity_logs`, `activity_by_action`, `login_logs`) đều đặt TTL 90 ngày (`default_time_to_live = 7776000`) để dữ liệu cũ tự hết hạn và không phình phân vùng theo thời gian.

##3.8. Thiết kế lưu trữ Neo4j

Neo4j lưu ba loại nút: User, Event và Tag. Bốn loại cạnh có hướng: User CREATED Event, Event TAGGED_WITH Tag, User INTERESTED_IN Tag và User FOLLOWS User. Mỗi nút có ràng buộc UNIQUE trên khoá MERGE (User.id, Event.id, Tag.name) để câu lệnh chạy nhiều lần vẫn không tạo nút trùng. Từ đồ thị này, hệ thống trả lời hai câu hỏi: sự kiện nào cùng nhãn với sở thích của người dùng, và những người dùng nào có sở thích giống nhau.

!FIG hinh/hinh_08_neo4j.png | Hình 3.5. Mô hình đồ thị và truy vấn gợi ý

!TAB Bảng 3.9. Mô hình đồ thị Neo4j
| Thành phần | Loại | Thuộc tính | Ý nghĩa |
| User | Nút | id, username, fullName | Người dùng |
| Event | Nút | id, title, startAt | Sự kiện |
| Tag | Nút | name | Nhãn sở thích |
| CREATED | Cạnh | — | Người dùng tạo sự kiện |
| TAGGED_WITH | Cạnh | — | Sự kiện mang nhãn |
| INTERESTED_IN | Cạnh | — | Người dùng quan tâm nhãn |
| FOLLOWS | Cạnh | — | Người dùng theo dõi người dùng khác |

##3.9. Ánh xạ chức năng sang cơ sở dữ liệu

Bảng 3.10 cho thấy mỗi chức năng đọc ghi ở đâu. Đây là bảng quan trọng nhất để kiểm tra tính hợp lý của kiến trúc.

!TAB Bảng 3.10. Ánh xạ chức năng sang cơ sở dữ liệu
| Chức năng | MongoDB | Redis | Cassandra | Neo4j |
| Đăng nhập | Đọc người dùng | Ghi phiên | Ghi nhật ký | — |
| Danh sách sự kiện | Đọc | Đệm 120 giây | Ghi nhật ký | — |
| Tạo sự kiện | Ghi | Xoá đệm | Ghi nhật ký | Tạo nút, cạnh nhãn |
| Hoàn thành | Ghi trạng thái | Tăng điểm, xoá đệm | Ghi nhật ký | — |
| Ghi chú | Đọc, ghi | — | Ghi nhật ký | — |
| Gợi ý AI | Đọc sự kiện chưa xong và ghi chú | — | — | — |
| Gợi ý quan hệ | — | — | — | Đọc sở thích, quan hệ |
| Hoạt động | — | Đọc điểm | Đọc lịch sử, thống kê | — |
| Nhắc nhở | — | Đọc hàng đợi, khoá | Ghi nhật ký | — |

##3.10. Thiết kế API

API theo phong cách REST, dữ liệu trao đổi là JSON, xác thực bằng token đặt trong header Authorization. Bảng 3.11 liệt kê các nhóm endpoint chính.

!TAB Bảng 3.11. Các nhóm API chính
| Nhóm | Endpoint tiêu biểu | Xác thực |
| Xác thực | POST /api/auth/register, /login, /logout, /otp/request, /otp/verify | Không (trừ logout)|
| Sự kiện | GET, POST /api/events; PUT, DELETE /api/events/:id | Có |
| Hoàn thành | PATCH /api/events/:id/complete | Có |
| Ghi chú | GET, POST /api/notes; PUT, DELETE /api/notes/:id | Có |
| Gợi ý AI | POST /api/ai/suggestions | Có |
| Đồ thị | GET /api/graph/tags, /suggest-events, /similar-users, /related-events/:eventId, /connection/:userId; POST /interest, /follow/:userId | Có |
| Nhật ký | GET /api/logs/history, /history/:action, /daily-stats | Có |
| Điểm | GET /api/leaderboard/me | Có |

Mọi phản hồi lỗi dùng cùng một dạng: trường `error` bằng tiếng Việt và mã trạng thái phù hợp (400, 401, 403, 404, 409, 500). Cách thống nhất này giúp frontend hiển thị lỗi mà không cần xử lý riêng từng endpoint.

##3.11. Luồng tạo sự kiện

Khi người dùng gửi form, frontend kiểm tra nhanh các trường bắt buộc rồi gọi POST /api/events. Backend xác thực token, lấy mã người dùng, kiểm tra lại dữ liệu, ghi tài liệu vào MongoDB, xoá bộ nhớ đệm của người đó, đặt nhắc nhở vào hàng đợi Redis, đồng bộ đồ thị Neo4j (nút Event, cạnh CREATED và TAGGED_WITH), rồi ghi nhật ký vào Cassandra. Hình 3.6 mô tả trình tự này.

!FIG hinh/hinh_04_luong_tao_su_kien.png | Hình 3.6. Luồng xử lý khi tạo sự kiện

Điểm cần lưu ý là thứ tự ghi: MongoDB trước vì đó là nguồn sự thật; các hệ sau là phụ. Nếu Cassandra hoặc Neo4j lỗi, API vẫn trả thành công và ghi cảnh báo vào log, vì việc mất một dòng nhật ký không đáng để người dùng mất dữ liệu vừa tạo.

##3.12. Luồng nhắc nhở

Bộ lập lịch chạy mỗi phút bằng `cron.schedule('* * * * *', ...)`. Lớp xử lý gọi `acquireLock('reminder-job', 25)`: nếu nhận được khoá thì tiếp tục, ngược lại bỏ qua lượt này để tránh hai tiến trình cùng xử lý. Trong lượt chạy, nhắc đến hạn được lấy bằng script Lua `CLAIM_DUE_SCRIPT` (`ZRANGEBYSCORE + ZREM + GET + DEL` nguyên tử) trên `reminders:due` nên mỗi nhắc chỉ được cấp cho đúng một tiến trình; phần tử thiếu payload cũng được loại khỏi hàng đợi ngay lúc claim. Trong lúc xử lý, bộ đếm heartbeat gia hạn khoá mỗi 10 giây bằng `extendLock` nếu lượt chạy kéo dài, và khoá luôn được giải phóng trong khối `finally` (TTL 25 giây đóng vai trò hết hạn dự phòng nếu tiến trình dừng đột ngột). Khi người dùng sửa hoặc xoá sự kiện, backend huỷ các nhắc cũ trong Redis trước khi đặt lịch mới.

!FIG hinh/hinh_05_luong_nhac_nho.png | Hình 3.7. Luồng xử lý nhắc nhở của bộ lập lịch

Trong phạm vi đồ án, hành động "gửi" được hiện thực là ghi nhật ký `reminder_sent` vào Cassandra và đánh dấu trạng thái đã nhắc để tra cứu trên lịch sử/giao diện. Việc gửi email hoặc tin nhắn đẩy thật được để lại như hướng phát triển, vì cần tài khoản dịch vụ bên ngoài ngoài phạm vi môn học.

##3.13. Luồng gợi ý bằng AI

Trang Gợi ý cho phép người dùng bấm tạo gợi ý. Backend chỉ đọc MongoDB: 20 sự kiện chưa hoàn thành sắp theo thời điểm bắt đầu và 8 ghi chú mới nhất của người đó, kèm thời điểm hiện tại. Ngữ cảnh này được đưa vào lời nhắc gửi tới mô hình ngôn ngữ, kèm mẫu trả lời đúng ba dòng. Backend gỡ từng dòng bằng biểu thức chính quy, bỏ dòng không khớp mẫu, chuyển thời gian sang ISO và chỉ giữ các mục nằm trong tương lai; kết quả cuối cùng trả về frontend gồm văn bản thô, danh sách đã gỡ và tên mô hình.

!FIG hinh/hinh_06_luong_goi_y_ai.png | Hình 3.8. Luồng gọi dịch vụ AI và kiểm tra kết quả

Việc gỡ và lọc lại kết quả là bắt buộc vì mô hình ngôn ngữ có thể trả về ngày trong quá khứ hoặc sai mẫu. Nếu không lọc, người dùng sẽ thêm vào lịch những mục vô nghĩa. Khi dịch vụ AI lỗi hoặc quá hạn 30 giây, API trả 502 hoặc 504 và không ghi gì vào MongoDB.

##3.14. Luồng hoàn thành và lặp lại

Khi người dùng đánh dấu hoàn thành, backend dùng `findOneAndUpdate` với điều kiện `status ≠ 'done'` nên chỉ lần gọi đầu tiên mới đổi trạng thái thật; các lần gọi sau trả `alreadyDone: true` và điểm 0. Điểm cộng phụ thuộc mức ưu tiên: high 15, medium 10, low 5. Backend xoá bộ nhớ đệm, cộng điểm trên Redis và ghi nhật ký kèm số điểm. Nếu sự kiện có cấu hình lặp lại, backend tạo lần kế tiếp: cộng một ngày, bảy ngày hoặc một tháng tuỳ `recurrence.rule`, giữ nguyên thời lượng và chỉ tạo khi thời điểm kế tiếp không vượt `until`; lần kế tiếp cũng được đặt nhắc, đồng bộ Neo4j và ghi log.

!FIG hinh/hinh_09_hoan_thanh.png | Hình 3.9. Luồng hoàn thành sự kiện và tạo lần lặp kế tiếp
