# -*- coding: utf-8 -*-
"""Nội dung Chương 1 – 3 của báo cáo."""


def chuong_1(bc):
    bc.chapter("CHƯƠNG 1. TỔNG QUAN ĐỀ TÀI", page_break=False)

    bc.h2("1.1. Lý do chọn đề tài")
    bc.para("Một sự kiện lịch trình không chỉ có thời điểm bắt đầu và kết thúc. Nó còn kéo theo "
            "danh sách nhắc nhở với nhiều mốc thời gian, danh sách việc cần làm, nhãn phân loại, mức ưu "
            "tiên và trạng thái thay đổi liên tục. Ngoài dữ liệu đó, hệ thống còn có ba loại dữ liệu khác: "
            "phiên đăng nhập có hạn ngắn, dòng "
            "sự kiện ghi nhận hành động theo thời gian phục vụ tra cứu lịch sử, và mạng quan hệ giữa người "
            "dùng – sự kiện – nhãn phục vụ gợi ý.")
    bc.para("Nếu triển khai toàn bộ trên một hệ quản trị quan hệ, ba loại dữ liệu sau đều trở nên gượng ép. "
            "Phiên đăng nhập và bộ đếm điểm năng suất là dữ liệu khoá – giá trị có thời hạn, nếu lưu trong "
            "bảng quan hệ sẽ phải kèm theo tác vụ dọn dẹp định kỳ và chịu chi phí ghi không cần thiết. Nhật "
            "ký hoạt động tăng theo thời gian, chỉ ghi và đọc tuần tự, nên một bảng quan hệ có index ngày "
            "tháng sẽ phình rất nhanh. Còn truy vấn gợi ý theo quan hệ nhiều bước (người dùng quan tâm nhãn, "
            "sự kiện cũng mang nhãn đó) là bài toán duyệt đồ thị, khi viết bằng SQL sẽ cần nhiều phép nối "
            "và chi phí tăng theo số bước.")
    bc.para("Đồ án dùng bốn hệ NoSQL, mỗi hệ phụ trách loại dữ liệu hợp với nó. Cách này gọi là "
            "polyglot persistence: dùng nhiều hệ quản trị trong một hệ thống thay vì một hệ duy nhất.")

    bc.h2("1.2. Mục tiêu của đồ án")
    bc.bullets([
        "Xây dựng ứng dụng web quản lý lịch trình cá nhân có các chức năng: đăng ký, đăng nhập, tạo và "
        "quản lý sự kiện, ghi chú, nhắc nhở theo thời gian, tra cứu lịch sử hoạt động, bảng xếp hạng năng "
        "suất và gợi ý sự kiện theo sở thích.",
        "Sử dụng bốn hệ quản trị cơ sở dữ liệu NoSQL thuộc bốn mô hình khác nhau: MongoDB (document), "
        "Redis (key-value), Cassandra (column-family) và Neo4j (graph).",
        "Thiết kế khoá và mô hình dữ liệu phù hợp với từng hệ quản trị, giải thích được vì sao chọn "
        "partition key, TTL, hay hướng quan hệ như trong báo cáo.",
        "Chứng minh bằng thực nghiệm rằng các cơ chế đặc thù của NoSQL hoạt động đúng: cache có thời hạn, "
        "hàng đợi nhắc nhở bằng sorted set, ghi log theo partition tháng, và truy vấn gợi ý bằng Cypher.",
    ])

    bc.h2("1.3. Phạm vi của đồ án")
    bc.para("Hệ thống là ứng dụng web chạy trên môi trường phát triển cục bộ, gồm một backend Node.js/Express "
            "và một frontend React. Bốn cơ sở dữ liệu được khởi chạy bằng Docker Compose để bảo đảm môi trường "
            "tái lập được trên máy khác. Phạm vi dữ liệu gồm tài khoản người dùng, sự kiện, ghi chú, nhật ký "
            "hoạt động, điểm năng suất và đồ thị sở thích. Hệ thống không bao gồm thanh toán, chia sẻ lịch "
            "công khai hay đồng bộ với dịch vụ lịch bên ngoài.")
    bc.table("1.1", ["CSDL", "Mô hình", "Vai trò trong hệ thống"], [
        ["MongoDB", "Document", "Dữ liệu nghiệp vụ chính: người dùng, sự kiện, ghi chú"],
        ["Redis", "Key-value", "Phiên đăng nhập, OTP, cache danh sách, hàng đợi nhắc nhở, bảng xếp hạng"],
        ["Cassandra", "Column-family", "Nhật ký hoạt động, lịch sử đăng nhập, thống kê theo ngày"],
        ["Neo4j", "Graph", "Quan hệ người dùng – sự kiện – nhãn, gợi ý và tìm đường kết nối"],
    ], widths=[2.8, 3.2, 9.5], font=11,
        note="Nguồn: tổng hợp từ cấu hình hệ thống và mã nguồn backend.")

    bc.h2("1.4. Đối tượng sử dụng")
    bc.para("Người dùng cuối là cá nhân có nhu cầu quản lý lịch làm việc và học tập hằng ngày. Ngoài actor "
            "là con người, hệ thống còn một actor không phải con người là tiến trình cron chạy mỗi phút để "
            "xử lý nhắc nhở đến hạn. Việc xác định rõ actor thứ hai rất quan trọng, vì nó là nguồn ghi dữ "
            "liệu vào Cassandra mà không đi qua bất kỳ yêu cầu HTTP nào.")

    bc.h2("1.5. Phương pháp thực hiện")
    bc.bullets([
        "Khảo sát yêu cầu và phân loại dữ liệu theo bốn nhóm: tài liệu, khoá – giá trị, chuỗi thời gian "
        "và đồ thị.",
        "Thiết kế mô hình dữ liệu cho từng hệ quản trị theo nguyên tắc thiết kế hướng truy vấn.",
        "Cài đặt backend, frontend và các script khởi tạo dữ liệu mẫu.",
        "Kiểm thử bằng bộ kịch bản API thực thi trên hệ thống đang chạy, ghi lại mã trạng thái và thông "
        "điệp lỗi thật (xem Chương 5).",
        "Đánh giá kết quả, chỉ ra ưu điểm, hạn chế và lộ trình cải tiến.",
    ])

    bc.h2("1.6. Bố cục báo cáo")
    bc.para("Báo cáo gồm sáu chương. Chương 1 trình bày lý do, mục tiêu và phạm vi. Chương 2 hệ thống hoá cơ "
            "sở lý thuyết về NoSQL, định lý CAP, bốn mô hình dữ liệu và bốn hệ quản trị được chọn. Chương 3 "
            "phân tích yêu cầu và thiết kế hệ thống, bao gồm thiết kế khoá cho từng cơ sở dữ liệu. Chương 4 "
            "trình bày phần triển khai với các đoạn mã chính. Chương 5 là kiểm thử và đánh giá, trong đó có "
            "bảng kết quả 19 kịch bản và danh sách lỗi phát hiện được. Chương 6 kết luận và nêu hướng phát "
            "triển. Phần cuối gồm tài liệu tham khảo và bốn phụ lục.")



def chuong_2(bc):
    bc.chapter("CHƯƠNG 2. CƠ SỞ LÝ THUYẾT")

    bc.h2("2.1. Khái niệm cơ sở dữ liệu NoSQL")
    bc.para("NoSQL (Not only SQL) là nhóm hệ quản trị cơ sở dữ liệu không dùng mô hình quan hệ với bảng và "
            "khoá ngoại làm nền tảng, cũng không bắt buộc ngôn ngữ truy vấn SQL. Thuật ngữ này xuất hiện từ "
            "khoảng năm 2009 khi các công ty web lớn cần lưu lượng dữ liệu vượt quá khả năng mở rộng theo "
            "chiều dọc của máy chủ quan hệ truyền thống.")
    bc.para("Ba động lực chính dẫn đến sự ra đời của NoSQL là: (i) dữ liệu bán cấu trúc hoặc không có lược "
            "đồ cố định, ví dụ nhật ký, hồ sơ người dùng có nhiều trường tuỳ chọn; (ii) yêu cầu mở rộng theo "
            "chiều ngang bằng cách thêm máy chủ rẻ tiền thay vì nâng cấu hình một máy; (iii) yêu cầu độ trễ "
            "thấp và tính sẵn sàng cao, chấp nhận nhất quán cuối cùng thay vì nhất quán tức thời. Đồ án này "
            "rơi vào cả ba trường hợp: sự kiện có nhiều trường tuỳ chọn, nhật ký hoạt động tăng vô hạn, và "
            "phiên đăng nhập cần truy xuất nhanh.")

    bc.h2("2.2. Định lý CAP và mô hình BASE")
    bc.para("Định lý CAP phát biểu rằng một hệ thống phân tán chỉ có thể bảo đảm đồng thời hai trong ba tính "
            "chất: Consistency (nhất quán), Availability (sẵn sàng) và Partition tolerance (chịu phân vùng "
            "mạng). Trong thực tế, phân vùng mạng là điều không thể tránh khỏi, nên lựa chọn thật sự là giữa "
            "nhất quán và sẵn sàng khi có sự cố.")
    bc.para("Các hệ quản trị trong đồ án nằm ở những vị trí khác nhau trên phổ này. MongoDB với một node "
            "triển khai mặc định ưu tiên nhất quán mạnh: đọc sau khi ghi thấy ngay dữ liệu mới. Cassandra "
            "nghiêng về phía sẵn sàng và chịu phân vùng, với mức nhất quán điều chỉnh được ở từng truy vấn. "
            "Redis là khoá – giá trị trong bộ nhớ, nhất quán mạnh trong một node nhưng không phải nơi lưu trữ "
            "bền duy nhất. Neo4j bảo đảm giao dịch ACID đầy đủ cho các thao tác đồ thị.")
    bc.para("Mô hình BASE (Basically Available, Soft state, Eventual consistency) là cách nhìn bổ sung cho "
            "ACID: hệ thống luôn sẵn sàng ở mức cơ bản, trạng thái có thể tạm thời khác nhau giữa các bản sao, "
            "và cuối cùng sẽ hội tụ về một giá trị. Trong đồ án, phần nhật ký và đồng bộ đồ thị mang tính BASE: "
            "khi tạo một sự kiện, bản ghi trong MongoDB được ghi trước, sau đó mới đến cache, đồ thị và nhật "
            "ký. Nếu một bước sau thất bại, dữ liệu chính vẫn đúng nhưng các hệ phụ có thể lệch tạm thời. "
            "Đó là đánh đổi có chủ đích và được phân tích kỹ ở mục 5.6.")

    bc.h2("2.3. Bốn mô hình dữ liệu NoSQL")

    bc.h3("2.3.1. Mô hình tài liệu (document)")
    bc.para("Đơn vị dữ liệu là một tài liệu, thường ở định dạng JSON hoặc BSON, có thể lồng nhau tuỳ ý. Mỗi "
            "tài liệu tự mang lược đồ của mình, nên hai tài liệu cùng bộ sưu tập có thể có trường khác nhau. "
            "Truy vấn theo trường, theo trường lồng, kết hợp sắp xếp và tổng hợp. Ưu điểm là mô hình dữ liệu "
            "gần với đối tượng trong mã nguồn, đọc cả cụm dữ liệu liên quan chỉ bằng một lần truy vấn mà "
            "không cần phép nối. Nhược điểm là dữ liệu lồng sâu khó cập nhật từng phần và dễ trùng lặp.")

    bc.h3("2.3.2. Mô hình khoá – giá trị (key-value)")
    bc.para("Đơn vị dữ liệu là cặp khoá và giá trị, trong đó giá trị là dạng đơn giản như chuỗi, số, hoặc cấu "
            "trúc dữ liệu phức tạp do hệ quản trị hỗ trợ. Truy vấn chỉ theo khoá với độ phức tạp gần như hằng "
            "số. Ngoài kiểu chuỗi, Redis còn cung cấp danh sách, tập hợp, tập hợp có thứ tự (sorted set) và "
            "bảng băm. Sorted set với điểm số là nền tảng cho hai cấu trúc quan trọng trong đồ án: hàng đợi "
            "theo thời gian và bảng xếp hạng. Ưu điểm là tốc độ và TTL tự động; nhược điểm là không truy vấn "
            "được theo nội dung giá trị.")

    bc.h3("2.3.3. Mô hình họ cột (column-family)")
    bc.para("Dữ liệu được tổ chức thành bảng có hàng và cột, nhưng khác mô hình quan hệ ở chỗ mỗi hàng chỉ "
            "cần khai báo các cột mà nó sử dụng, và bảng được phân tán theo khoá phân vùng. Khoá chính gồm "
            "phần phân vùng quyết định node nào giữ dữ liệu, và phần sắp xếp quyết định thứ tự các hàng trong "
            "phân vùng. Thiết kế hướng truy vấn là bắt buộc: mỗi truy vấn cần một bảng được thiết kế riêng, "
            "không có phép nối. Ưu điểm là ghi rất nhanh và mở rộng tuyến tính; nhược điểm là mô hình dữ "
            "liệu phải thiết kế trước theo câu hỏi nghiệp vụ.")

    bc.h3("2.3.4. Mô hình đồ thị (graph)")
    bc.para("Đơn vị dữ liệu là nút và cạnh, cả hai đều có nhãn và thuộc tính. Truy vấn biểu diễn đường đi, "
            "ví dụ từ người dùng đi theo quan hệ quan tâm đến nhãn rồi đi ngược đến sự kiện. Chi phí duyệt phụ "
            "thuộc số bước chứ không phụ thuộc tổng số bản ghi, nên mô hình đồ thị xử lý bài toán gợi ý và "
            "tìm đường kết nối tốt hơn hẳn phép nối nhiều tầng. Ưu điểm là truy vấn quan hệ tự nhiên và trực "
            "quan; nhược điểm là không phù hợp với báo cáo tổng hợp số lượng lớn.")

    bc.table("2.1", ["Tiêu chí", "Mô hình quan hệ", "NoSQL"], [
        ["Đơn vị dữ liệu", "Bảng, hàng, cột cố định", "Tài liệu, cặp khoá – giá trị, họ cột, nút – cạnh"],
        ["Lược đồ", "Cố định, thay đổi cần migration", "Linh hoạt, thường không bắt buộc"],
        ["Mở rộng", "Chủ yếu dọc (nâng cấu hình máy)", "Ngang (thêm node vào cụm)"],
        ["Giao dịch", "ACID đầy đủ", "Thường ACID cục bộ, một số hệ hỗ trợ BASE"],
        ["Phép nối", "Hỗ trợ tốt", "Thường không có, phải nhúng dữ liệu hoặc thiết kế bảng phụ"],
        ["Ngôn ngữ truy vấn", "SQL chuẩn hoá", "API riêng, CQL, Cypher, lệnh Redis"],
        ["Phù hợp với", "Dữ liệu có cấu trúc ổn định, báo cáo", "Dữ liệu lớn, bán cấu trúc, thời gian thực"],
    ], widths=[3.4, 5.6, 6.5], font=10.5,
        note="Nguồn: tổng hợp từ [1], [7].")

    bc.table("2.2", ["Mô hình", "Đơn vị dữ liệu", "Hệ quản trị đại diện", "Bài toán tiêu biểu"], [
        ["Document", "Tài liệu JSON/BSON", "MongoDB, CouchDB", "Hồ sơ người dùng, danh mục sản phẩm"],
        ["Key-value", "Cặp khoá – giá trị", "Redis, Memcached", "Cache, phiên đăng nhập, bộ đếm"],
        ["Column-family", "Hàng có cột động, phân vùng", "Cassandra, HBase", "Nhật ký, chuỗi thời gian"],
        ["Graph", "Nút và cạnh", "Neo4j, Neptune", "Mạng xã hội, gợi ý, phát hiện gian lận"],
    ], widths=[2.9, 4.2, 4.0, 4.4], font=10.5,
        note="Nguồn: tổng hợp từ [1], [7].")

    bc.h2("2.4. Polyglot persistence")
    bc.para("Polyglot persistence là cách thiết kế dùng nhiều hệ quản trị cơ sở dữ liệu trong cùng một hệ "
            "thống, mỗi hệ phụ trách loại dữ liệu mà nó tối ưu. Cách làm này đổi lấy sự phức tạp vận hành và "
            "bài toán nhất quán giữa các hệ, nhưng bù lại hiệu năng và độ rõ ràng trong thiết kế.")
    bc.para("Đánh đổi này thấy rõ trong Chương 5: "
            "khi bước đồng bộ sang Neo4j thất bại, sự kiện vẫn tồn tại trong MongoDB nhưng không có trong đồ "
            "thị, dẫn đến dữ liệu lệch giữa hai hệ. Đây chính là bài học thực nghiệm về cái giá của polyglot "
            "persistence, và cũng là nội dung của nhóm cải tiến ưu tiên cao nhất trong Chương 6.")

    bc.h2("2.5. Bốn hệ quản trị cơ sở dữ liệu được lựa chọn")

    bc.h3("2.5.1. MongoDB")
    bc.para("MongoDB lưu dữ liệu dưới dạng BSON, hỗ trợ tài liệu lồng nhau, mảng, chỉ mục nhiều trường, chỉ "
            "mục văn bản và khung tổng hợp (aggregation pipeline). Trong đồ án, MongoDB giữ ba bộ sưu tập "
            "users, events và notes. Điểm mạnh được khai thác là nhúng: danh sách nhắc nhở và danh sách việc "
            "cần làm nằm ngay trong tài liệu sự kiện, nên đọc một sự kiện là có đủ dữ liệu liên quan mà không "
            "cần phép nối. Chỉ mục văn bản trên tiêu đề và mô tả phục vụ tìm kiếm.")

    bc.h3("2.5.2. Redis")
    bc.para("Redis là kho dữ liệu trong bộ nhớ, hỗ trợ nhiều cấu trúc dữ liệu và TTL ở mức từng khoá. Đồ án "
            "dùng Redis cho năm mục đích khác nhau: phiên đăng nhập có hạn 24 giờ, mã OTP hạn 5 phút, cache "
            "danh sách sự kiện hạn 120 giây, hàng đợi nhắc nhở bằng sorted set với điểm số là thời điểm chạy, "
            "và bảng xếp hạng năng suất cũng bằng sorted set. Thêm vào đó là khoá phân tán cho cron job.")

    bc.h3("2.5.3. Cassandra")
    bc.para("Cassandra là cơ sở dữ liệu phân tán theo mô hình họ cột, ghi rất nhanh và mở rộng tuyến tính. "
            "Đồ án dùng Cassandra cho nhật ký hoạt động, lịch sử đăng nhập và thống kê theo ngày. Quyết định "
            "thiết kế quan trọng nhất là chọn khoá phân vùng gồm mã người dùng và tháng, để mỗi phân vùng có "
            "kích thước bị chặn trên và truy vấn theo tháng chỉ đọc một phân vùng. Cassandra cũng là ví dụ rõ "
            "nhất cho nguyên tắc không có phép nối: mỗi câu hỏi cần một bảng riêng.")

    bc.h3("2.5.4. Neo4j")
    bc.para("Neo4j lưu dữ liệu dưới dạng đồ thị có nhãn, truy vấn bằng Cypher. Đồ án dùng ba loại nút User, "
            "Event, Tag và bốn loại quan hệ CREATED, TAGGED_WITH, INTERESTED_IN, FOLLOWS. Truy vấn gợi ý "
            "sự kiện là một mẫu hai bước nhảy, truy vấn người dùng tương tự là mẫu chia sẻ nhãn, và tìm đường "
            "kết nối dùng shortestPath. Loại truy vấn đó mô hình quan hệ phải xử lý bằng nhiều phép tự "
            "nối, còn Cypher diễn đạt gần như trực tiếp bằng hình vẽ.")

    bc.table("2.3", ["CSDL", "Kiểu lưu trữ", "Điểm mạnh được khai thác", "Hạn chế cần lưu ý"], [
        ["MongoDB", "BSON trên đĩa, có chỉ mục", "Tài liệu lồng nhau, chỉ mục đa trường, tổng hợp",
         "Không có giao dịch phân tán nhiều hệ"],
        ["Redis", "Bộ nhớ, có thể ghi xuống đĩa", "TTL, sorted set, độ trễ dưới mili giây",
         "Dữ liệu mất khi không cấu hình bền vững"],
        ["Cassandra", "SSTable trên đĩa, nhiều node", "Ghi nhanh, phân vùng theo thời gian, mở rộng ngang",
         "Không nối bảng, truy vấn phải thiết kế trước"],
        ["Neo4j", "Đồ thị có chỉ mục trên nút", "Duyệt quan hệ nhiều bước, Cypher trực quan",
         "Không phù hợp tổng hợp số liệu lớn"],
    ], widths=[2.6, 4.0, 5.2, 4.0], font=10.5,
        note="Nguồn: tổng hợp từ tài liệu chính thức [2], [3], [4], [5].")

    bc.h2("2.6. Tiêu chí lựa chọn hệ quản trị cho từng loại dữ liệu")
    bc.para("Đồ án dùng bốn câu hỏi để quyết định đặt dữ liệu ở đâu. Thứ nhất, dữ liệu có cần bền vững và là "
            "nguồn sự thật hay không; nếu có thì thuộc MongoDB. Thứ hai, dữ liệu có thời hạn ngắn và cần đọc "
            "cực nhanh hay không; nếu có thì thuộc Redis. Thứ ba, dữ liệu có phải là dòng sự kiện chỉ ghi thêm "
            "theo thời gian hay không; nếu có thì thuộc Cassandra. Thứ tư, câu hỏi nghiệp vụ có phải là duyệt "
            "quan hệ nhiều bước hay không; nếu có thì thuộc Neo4j. Bốn câu hỏi này được áp dụng nhất quán "
            "trong toàn bộ Chương 3 và là cơ sở để giải thích bảng ánh xạ chức năng.")


def chuong_3(bc):
    bc.chapter("CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG")

    bc.h2("3.1. Yêu cầu chức năng")
    bc.para("Các yêu cầu chức năng được nhóm theo miền nghiệp vụ để tiện ánh xạ sang cơ sở dữ liệu. Mỗi yêu "
            "cầu đều gắn với ít nhất một hệ quản trị cụ thể, thể hiện ở cột cuối của bảng dưới đây.")
    bc.table("3.1", ["Mã", "Chức năng", "Mô tả", "CSDL liên quan"], [
        ["F1", "Đăng ký, đăng nhập", "Tạo tài khoản, xác thực, duy trì phiên làm việc", "MongoDB, Redis"],
        ["F2", "Quản lý sự kiện", "Tạo, xem, sửa, xoá sự kiện; lọc theo thời gian, trạng thái, nhãn",
         "MongoDB, Redis, Neo4j"],
        ["F3", "Nhắc nhở", "Đặt nhiều mốc nhắc trước giờ bắt đầu, tự động gửi khi đến hạn",
         "Redis, Cassandra"],
        ["F4", "Ghi chú", "Ghi chú gắn với sự kiện, ghim lên đầu, tìm kiếm văn bản", "MongoDB"],
        ["F5", "Lịch sử hoạt động", "Tra cứu hành động theo tháng, thống kê số hoạt động theo ngày",
         "Cassandra"],
        ["F6", "Bảng xếp hạng", "Cộng điểm khi hoàn thành sự kiện, xếp hạng theo điểm năng suất", "Redis"],
        ["F7", "Gợi ý", "Gợi ý sự kiện theo sở thích, tìm người dùng tương tự, tìm đường kết nối",
         "Neo4j"],
        ["F8", "Xác thực OTP", "Sinh mã dùng một lần có thời hạn để xác thực", "Redis"],
    ], widths=[1.2, 3.6, 7.4, 3.6], font=10.5,
        note="Nguồn: docs/PLAN.md và mã nguồn backend/src/routes.")

    bc.h2("3.2. Yêu cầu phi chức năng")
    bc.table("3.2", ["Mã", "Yêu cầu", "Tiêu chí đánh giá"], [
        ["N1", "Hiệu năng đọc", "Danh sách sự kiện lần đọc thứ hai phải trả từ cache Redis"],
        ["N2", "Thời gian phản hồi", "Các API đọc phổ biến dưới 200 ms trong môi trường cục bộ"],
        ["N3", "Bảo mật xác thực", "Mật khẩu băm bằng bcrypt; phiên lưu Redis và huỷ được khi đăng xuất"],
        ["N4", "Cách ly dữ liệu", "Mọi truy vấn sự kiện và ghi chú phải lọc theo mã người dùng"],
        ["N5", "Khả năng chịu lỗi", "Một hệ quản trị phụ gặp sự cố không được làm mất dữ liệu chính"],
        ["N6", "Tính tái lập", "Bốn cơ sở dữ liệu khởi chạy bằng một lệnh Docker Compose"],
        ["N7", "Khả năng mở rộng", "Cassandra và Neo4j có thể thêm node mà không đổi mã ứng dụng"],
    ], widths=[1.2, 4.0, 10.6], font=10.5,
        note="Nguồn: phân tích yêu cầu của nhóm thực hiện.")

    bc.h2("3.3. Actor và use case")
    bc.table("3.3", ["Actor", "Use case chính", "Ghi chú"], [
        ["Người dùng", "Đăng ký, đăng nhập, quản lý sự kiện, ghi chú, xem lịch sử, xem xếp hạng",
         "Tác nhân chính, thao tác qua giao diện web"],
        ["Người dùng", "Khai báo sở thích, xem gợi ý, theo dõi người dùng khác",
         "Tính năng đồ thị"],
        ["Hệ thống (cron)", "Quét nhắc nhở đến hạn, ghi nhật ký, xoá khỏi hàng đợi",
         "Chạy mỗi phút, dùng khoá phân tán"],
    ], widths=[2.8, 8.4, 4.6], font=10.5)

    bc.para("Use case “tạo sự kiện” được mô tả chi tiết vì nó đi qua cả bốn cơ sở dữ liệu. Người dùng nhập "
            "tiêu đề, thời gian, nhãn và số phút nhắc trước. Hệ thống kiểm tra phiên, ghi tài liệu vào MongoDB, "
            "xoá cache danh sách của người dùng, đồng bộ nút sự kiện và quan hệ nhãn sang Neo4j, đẩy các mốc "
            "nhắc vào sorted set của Redis, và ghi một dòng nhật ký vào Cassandra. Chỉ khi tất cả hoàn tất, "
            "API mới trả về mã 201. Luồng này được vẽ ở Hình 3.4 và phân tích ở mục 3.11.1.")

    bc.h2("3.4. Kiến trúc tổng thể")
    bc.para("Hệ thống gồm ba tầng. Tầng trình bày là ứng dụng React chạy trên Vite ở cổng 5173, giao tiếp với "
            "backend qua đường dẫn /api được Vite chuyển tiếp sang cổng 3001, nhờ đó trình duyệt không gặp vấn "
            "đề CORS khi phát triển. Tầng nghiệp vụ là Node.js/Express, chịu trách nhiệm xác thực, kiểm tra dữ "
            "liệu, điều phối ghi giữa các cơ sở dữ liệu và chạy cron. Tầng lưu trữ gồm bốn hệ quản trị chạy "
            "trong Docker.")
    bc.figure("3.1")
    bc.para("Backend là nơi duy nhất biết cả bốn cơ sở dữ liệu; frontend chỉ gọi API nên có thể thay đổi hệ "
            "quản trị phía sau mà không sửa giao diện. Ngược lại, mọi bất nhất quán giữa bốn hệ đều phải được "
            "xử lý trong backend, vì không có cơ chế giao dịch phân tán nào giữa bốn hệ quản trị khác nhau.")

    bc.h2("3.5. Thiết kế dữ liệu trên MongoDB")

    bc.h3("3.5.1. Bộ sưu tập users")
    bc.table("3.4", ["Trường", "Kiểu", "Mô tả"], [
        ["_id", "ObjectId", "Khoá chính do MongoDB sinh"],
        ["username", "String", "Tên đăng nhập, duy nhất"],
        ["email", "String", "Thư điện tử, duy nhất"],
        ["passwordHash", "String", "Mật khẩu băm bằng bcrypt, không bao giờ trả ra API"],
        ["fullName", "String", "Tên hiển thị"],
        ["settings", "Object", "Tuỳ chọn giao diện và nhắc nhở của người dùng"],
        ["tags", "Array<String>", "Nhãn quan tâm, dùng khởi tạo đồ thị"],
    ], widths=[3.6, 3.4, 8.8], font=10.5,
        note="Nguồn: backend/src/models/User.js.")

    bc.h3("3.5.2. Bộ sưu tập events")
    bc.para("Bộ sưu tập trung tâm là events. Hai quyết định thiết kế quan trọng là nhúng danh sách nhắc nhở và "
            "nhúng danh sách việc cần làm ngay trong tài liệu sự kiện. Lý do: hai danh sách này luôn được đọc "
            "cùng sự kiện và không bao giờ được truy vấn độc lập, nên nhúng loại bỏ hoàn toàn phép nối và giữ "
            "tính nguyên tử khi cập nhật một sự kiện.")
    bc.table("3.5", ["Trường", "Kiểu", "Mô tả"], [
        ["userId", "String", "Chủ sở hữu sự kiện, có chỉ mục"],
        ["title", "String", "Tiêu đề, bắt buộc"],
        ["description", "String", "Mô tả chi tiết"],
        ["location", "String", "Địa điểm"],
        ["startAt, endAt", "Date", "Thời gian bắt đầu và kết thúc"],
        ["allDay", "Boolean", "Sự kiện cả ngày"],
        ["categoryId", "String", "Mã danh mục"],
        ["tags", "Array<String>", "Nhãn phân loại, đồng bộ sang Neo4j"],
        ["priority", "Enum", "low, medium, high – quyết định điểm thưởng"],
        ["status", "Enum", "pending, done, cancelled"],
        ["recurrence", "Object", "Quy tắc lặp: none, daily, weekly, monthly và thời điểm kết thúc"],
        ["reminders", "Array<Object>", "Danh sách nhắc: minutesBefore, channel, sent, sentAt"],
        ["checklist", "Array<Object>", "Danh sách việc cần làm: text, done"],
        ["attachments", "Array<String>", "Đường dẫn tệp đính kèm"],
    ], widths=[3.8, 3.6, 8.4], font=10.5,
        note="Nguồn: backend/src/models/Event.js.")

    bc.h3("3.5.3. Bộ sưu tập notes")
    bc.table("3.6", ["Trường", "Kiểu", "Mô tả"], [
        ["userId", "String", "Chủ sở hữu ghi chú"],
        ["title", "String", "Tiêu đề ghi chú"],
        ["content", "String", "Nội dung, tham gia chỉ mục văn bản"],
        ["eventId", "String", "Liên kết mềm tới sự kiện, có thể rỗng"],
        ["tags", "Array<String>", "Nhãn phân loại"],
        ["pinned", "Boolean", "Ghim lên đầu danh sách"],
    ], widths=[3.8, 3.6, 8.4], font=10.5,
        note="Nguồn: backend/src/models/Note.js.")

    bc.h3("3.5.4. Chỉ mục và lý do")
    bc.table("3.7", ["Chỉ mục", "Loại", "Phục vụ truy vấn"], [
        ["userId", "Đơn", "Lọc mọi danh sách theo chủ sở hữu"],
        ["startAt", "Đơn", "Sắp xếp và lọc theo khoảng thời gian"],
        ["{userId, startAt}", "Phức hợp", "Truy vấn phổ biến nhất: lịch của một người trong khoảng ngày"],
        ["{title, description}", "Văn bản", "Tìm kiếm từ khoá bằng $text"],
        ["tags", "Đơn (đa trị)", "Lọc sự kiện theo nhãn"],
        ["categoryId", "Đơn", "Lọc theo danh mục"],
    ], widths=[3.8, 3.2, 8.8], font=10.5,
        note="Nguồn: backend/src/models/Event.js (các lệnh eventSchema.index).")

    bc.h3("3.5.5. Quyết định nhúng hay tham chiếu")
    bc.para("Quy tắc được áp dụng là: dữ liệu con chỉ thuộc về một tài liệu cha và luôn được đọc cùng cha thì "
            "nhúng; dữ liệu có vòng đời riêng, được truy vấn độc lập hoặc có thể tăng không giới hạn thì tham "
            "chiếu. Danh sách nhắc và việc cần làm thoả điều kiện thứ nhất nên được nhúng. Ghi chú có vòng đời "
            "riêng và có thể tìm kiếm độc lập nên nằm trong bộ sưu tập riêng, liên kết với sự kiện bằng "
            "eventId. Việc chọn tham chiếu mềm thay vì khoá ngoại là đặc trưng của mô hình tài liệu: nó không "
            "bảo đảm toàn vẹn tham chiếu, nhưng cho phép ghi chú tồn tại độc lập khi sự kiện bị xoá.")

    bc.h2("3.6. Thiết kế dữ liệu trên Redis")
    bc.para("Mỗi nhóm khoá được đặt tiền tố riêng để dễ quan sát và tránh xung đột. Thời gian sống được chọn "
            "theo vòng đời nghiệp vụ: phiên đăng nhập một ngày, OTP năm phút, cache danh sách hai phút. Hai "
            "nhóm không đặt TTL là hàng đợi nhắc nhở và bảng xếp hạng, vì chúng là dữ liệu nghiệp vụ thay vì "
            "dữ liệu tạm.")
    bc.table("3.8", ["Nhóm khoá", "Kiểu dữ liệu", "TTL", "Vai trò"], [
        ["`session:<token>`", "String", "24 giờ", "Phiên đăng nhập, ánh xạ token sang mã người dùng"],
        ["`otp:<email>`", "String", "5 phút", "Mã xác thực dùng một lần"],
        ["`cache:events:<userId>`", "String (JSON)", "120 giây", "Cache danh sách sự kiện của người dùng"],
        ["`cache:user:<id>`", "String (JSON)", "300 giây", "Cache hồ sơ người dùng"],
        ["`reminders:due`", "Sorted set", "Không", "Hàng đợi nhắc, điểm số là thời điểm chạy (mili giây)"],
        ["`reminder:payload:<id>`", "String (JSON)", "7 ngày", "Nội dung nhắc tương ứng với phần tử trong hàng đợi"],
        ["`leaderboard:productivity`", "Sorted set", "Không", "Bảng xếp hạng điểm năng suất"],
        ["`lock:job:<tên>`", "String", "25 giây", "Khoá phân tán cho cron, tránh hai tiến trình chạy chồng"],
    ], widths=[4.6, 3.0, 2.2, 6.0], font=10.5,
        note="Nguồn: backend/src/services/redisService.js.")

    bc.para("Việc dùng sorted set cho hàng đợi nhắc là quyết định trung tâm. Điểm số của mỗi phần tử là thời "
            "điểm cần chạy tính bằng mili giây, nên thao tác lấy các nhắc đã đến hạn chỉ là một lệnh "
            "ZRANGEBYSCORE với chi phí O(log N + M), không cần quét toàn bộ tập dữ liệu và không cần đến cơ "
            "sở dữ liệu đĩa. Huỷ một nhắc cũng là một lệnh ZREM theo đúng mã, rất phù hợp với thao tác sửa "
            "hoặc xoá sự kiện.")

    bc.h2("3.7. Thiết kế dữ liệu trên Cassandra")

    bc.h3("3.7.1. Lựa chọn khoá phân vùng")
    bc.para("Bảng nhật ký hoạt động cần trả lời câu hỏi “một người dùng đã làm gì trong tháng này”. Khoá phân "
            "vùng vì thế là cặp (user_id, year_month). Nếu chỉ dùng user_id, một người dùng hoạt động nhiều "
            "năm sẽ tạo ra phân vùng khổng lồ, làm nóng node và chậm dần – đây là lỗi thiết kế Cassandra phổ "
            "biến. Nếu chỉ dùng tháng, dữ liệu của mọi người dùng dồn vào cùng phân vùng. Cặp ghép này vừa "
            "giới hạn kích thước phân vùng vừa phân tán tải theo người dùng.")
    bc.figure("3.2")
    bc.para("Phần sắp xếp của khoá chính là (event_time, action) theo thứ tự giảm dần của thời gian, nên đọc "
            "50 hoạt động gần nhất không cần sắp xếp lại. Đánh đổi là không thể truy vấn hiệu quả theo loại "
            "hành động, vì action nằm trong phần sắp xếp chứ không phải khoá phân vùng. Vì vậy hệ thống có "
            "thêm bảng phụ activity_by_action với khoá phân vùng (user_id, action): cùng một dòng log được "
            "ghi vào hai bảng, đổi lại truy vấn “các lần đăng nhập gần nhất” chỉ đọc đúng một phân vùng.")

    bc.h3("3.7.2. Các bảng")
    bc.table("3.9", ["Bảng", "Khoá chính", "Mục đích"], [
        ["activity_logs", "((user_id, year_month), event_time, action)",
         "Nhật ký hành động, đọc theo người dùng và tháng"],
        ["activity_by_action", "((user_id, action), year_month, event_time)",
         "Bản sao theo chiều hành động, đọc trực tiếp một phân vùng"],
        ["login_logs", "((user_id), login_date, event_time)",
         "Lịch sử đăng nhập kèm địa chỉ IP, thiết bị, kết quả"],
        ["daily_activity_stats", "((user_id), day, action)",
         "Bộ đếm số hoạt động theo ngày và loại hành động"],
    ], widths=[4.0, 6.4, 5.6], font=10.5,
        note="Nguồn: database/cassandra/schema.cql.")

    bc.para("Cả bốn bảng đều được ghi tự động. Mỗi hành động ghi đi qua hàm logActivity: hàm này chèn một "
            "dòng vào activity_logs, một dòng tương ứng vào activity_by_action, rồi cộng một vào "
            "daily_activity_stats theo đúng ngày và loại hành động, "
            "nhờ vậy bảng đếm luôn khớp với số dòng nhật ký. Riêng đăng nhập đi thêm qua logLogin để ghi "
            "login_logs kèm địa chỉ IP, thiết bị và cờ thành công, kể cả khi mật khẩu sai. Vì counter của "
            "Cassandra chỉ cộng trừ được chứ không gán giá trị, dự án có thêm script rebuild-daily-stats "
            "tính lại bảng đếm từ activity_logs bằng cách bù phần chênh lệch, dùng khi dữ liệu bị lệch hoặc "
            "khi mới bật bảng đếm.")

    bc.h2("3.8. Thiết kế dữ liệu trên Neo4j")
    bc.para("Đồ thị gồm ba loại nút. Nút User mang mã người dùng trùng với ObjectId trong MongoDB, đây là điểm "
            "quan trọng để hai hệ nói về cùng một thực thể; script seed lấy mã này từ MongoDB thay vì tự đặt "
            "u1, u2 như bản đầu, nhờ vậy gợi ý và bảng xếp hạng đều trỏ về người dùng thật. Nút Event mang mã "
            "sự kiện và tiêu đề, được đồng bộ "
            "khi sự kiện được tạo. Nút Tag mang tên nhãn và được dùng chung giữa mọi người dùng, nhờ đó các "
            "sự kiện khác nhau có thể gặp nhau qua cùng một nhãn.")
    bc.figure("3.3")
    bc.table("3.10", ["Loại", "Tên", "Thuộc tính / Ý nghĩa"], [
        ["Nút", "User", "id, username, fullName"],
        ["Nút", "Event", "id, title, startAt"],
        ["Nút", "Tag", "name"],
        ["Quan hệ", "CREATED", "User tạo Event"],
        ["Quan hệ", "TAGGED_WITH", "Event mang Tag"],
        ["Quan hệ", "INTERESTED_IN", "User quan tâm Tag"],
        ["Quan hệ", "FOLLOWS", "User theo dõi User khác"],
    ], widths=[2.6, 4.2, 9.2], font=10.5,
        note="Nguồn: backend/src/services/graphService.js và database/neo4j/seed.cypher.")

    bc.para("Ba thuộc tính dùng để định danh nút là User.id, Event.id và Tag.name đều được khai báo ràng buộc "
            "duy nhất trong tệp seed và được bảo đảm lại mỗi khi backend khởi động. Ràng buộc này vừa ngăn hai "
            "nút trùng mã khi hai yêu cầu tạo cùng lúc, vừa tạo chỉ mục để câu lệnh MERGE tìm nút trực tiếp thay "
            "vì quét toàn bộ đồ thị.")

    bc.para("Bốn mẫu truy vấn Cypher dưới đây là phần cốt lõi của tính năng gợi ý. Chúng được viết theo cùng "
            "một nguyên tắc: bắt đầu từ nút người dùng, đi theo quan hệ, rồi tổng hợp bằng collect và count, "
            "cuối cùng sắp xếp theo mức độ khớp.")
    bc.code(
        "// 1. Gợi ý sự kiện theo nhãn mà người dùng quan tâm (loại sự kiện do chính họ tạo)\n"
        "MATCH (u:User {id: $userId})-[:INTERESTED_IN]->(t:Tag)<-[:TAGGED_WITH]-(e:Event)\n"
        "WHERE NOT (u)-[:CREATED]->(e)\n"
        "RETURN e.id AS eventId, e.title AS title,\n"
        "       collect(t.name) AS matchedTags, count(t) AS score\n"
        "ORDER BY score DESC LIMIT $limit\n"
        "\n"
        "// 2. Người dùng tương tự: cùng quan tâm ít nhất một nhãn\n"
        "MATCH (u:User {id: $userId})-[:INTERESTED_IN]->(t:Tag)<-[:INTERESTED_IN]-(other:User)\n"
        "WHERE other.id <> $userId\n"
        "RETURN other.id AS userId, other.username AS username,\n"
        "       collect(t.name) AS commonTags, count(t) AS common\n"
        "ORDER BY common DESC LIMIT $limit\n"
        "\n"
        "// 3. Sự kiện liên quan: chia sẻ nhãn với một sự kiện cho trước\n"
        "MATCH (e:Event {id: $eventId})-[:TAGGED_WITH]->(t:Tag)<-[:TAGGED_WITH]-(other:Event)\n"
        "WHERE other.id <> $eventId\n"
        "RETURN other.id AS eventId, other.title AS title,\n"
        "       collect(t.name) AS sharedTags, count(t) AS score\n"
        "ORDER BY score DESC LIMIT $limit\n"
        "\n"
        "// 4. Đường kết nối ngắn nhất giữa hai người dùng, tối đa 3 bước\n"
        "MATCH path = shortestPath((a:User {id: $userA})-[:FOLLOWS*..3]-(b:User {id: $userB}))\n"
        "RETURN [n IN nodes(path) | n.username] AS chain, length(path) AS hops")
    bc.para("Mẫu thứ nhất cần có điều kiện NOT (u)-[:CREATED]->(e): nếu thiếu, người dùng sẽ nhận lại chính "
            "sự kiện mình vừa tạo, làm gợi ý trở nên vô nghĩa. Mẫu thứ tư dùng shortestPath với giới hạn ba "
            "bước, phù hợp với mạng quan hệ nhỏ và tránh truy vấn bùng nổ khi đồ thị dày lên.")

    bc.h2("3.9. Ánh xạ chức năng sang cơ sở dữ liệu")
    bc.para("Bảng dưới đây là câu trả lời ngắn gọn cho câu hỏi trọng tâm của đồ án: vì sao mỗi chức năng nằm "
            "ở hệ quản trị đó.")
    bc.table("3.11", ["Chức năng", "CSDL chính", "Lý do lựa chọn"], [
        ["Lưu sự kiện, ghi chú, người dùng", "MongoDB",
         "Dữ liệu có cấu trúc lồng nhau, cần bền vững và truy vấn linh hoạt"],
        ["Phiên đăng nhập, OTP", "Redis", "Cần TTL tự động và đọc rất nhanh theo khoá"],
        ["Cache danh sách sự kiện", "Redis", "Nội dung đọc nhiều ghi ít, chấp nhận cũ trong 120 giây"],
        ["Hàng đợi nhắc nhở", "Redis", "Sorted set theo thời gian, thêm và huỷ đều O(log N)"],
        ["Bảng xếp hạng", "Redis", "ZINCRBY và ZREVRANGE cho kết quả tức thời"],
        ["Nhật ký hoạt động", "Cassandra", "Dòng sự kiện chỉ ghi thêm, tăng vô hạn, đọc theo tháng"],
        ["Thống kê theo ngày", "Cassandra", "Bộ đếm theo ngày, không cần giao dịch"],
        ["Gợi ý và quan hệ", "Neo4j", "Câu hỏi bản chất là duyệt đồ thị nhiều bước"],
    ], widths=[4.6, 2.8, 8.2], font=10.5,
        note="Nguồn: tổng hợp từ Chương 3 và mã nguồn.")

    bc.h2("3.10. Thiết kế API")
    bc.para("API theo phong cách REST, tiền tố /api, xác thực bằng token Bearer. Mọi endpoint sự kiện và ghi "
            "chú đều lọc theo mã người dùng lấy từ phiên, không tin tham số do client gửi lên.")
    bc.table("3.12", ["Nhóm", "Endpoint", "Mô tả"], [
        ["Xác thực", "`POST /api/auth/register`, `login`, `logout`", "Đăng ký, đăng nhập, đăng xuất"],
        ["Xác thực", "`GET /api/auth/me`", "Thông tin người dùng hiện tại"],
        ["Xác thực", "`POST /api/auth/otp/request`, `otp/verify`", "Sinh và kiểm tra mã OTP"],
        ["Sự kiện", "`GET /api/events`", "Danh sách, hỗ trợ lọc, tìm kiếm, sắp xếp, cache"],
        ["Sự kiện", "`POST /api/events`", "Tạo sự kiện, đồng bộ sang Neo4j và hàng đợi"],
        ["Sự kiện", "`PUT /api/events/:id`", "Cập nhật sự kiện"],
        ["Sự kiện", "`PATCH /api/events/:id/complete`", "Đánh dấu hoàn thành, cộng điểm"],
        ["Sự kiện", "`DELETE /api/events/:id`", "Xoá sự kiện"],
        ["Sự kiện", "`GET /api/events/stats`", "Thống kê theo trạng thái và mức ưu tiên"],
        ["Ghi chú", "`GET/POST/PUT/DELETE /api/notes`", "CRUD ghi chú"],
        ["Đồ thị", "`GET /api/graph/suggest-events`", "Gợi ý sự kiện theo sở thích"],
        ["Đồ thị", "`GET /api/graph/similar-users`", "Người dùng tương tự"],
        ["Đồ thị", "`POST /api/graph/interest`", "Khai báo quan tâm một nhãn"],
        ["Nhật ký", "`GET /api/logs/history`, `history/:action`, `daily-stats`", "Lịch sử và thống kê"],
        ["Xếp hạng", "`GET /api/leaderboard`, `/me`", "Bảng xếp hạng và điểm cá nhân"],
    ], widths=[2.4, 7.6, 5.6], font=10,
        note="Nguồn: backend/src/routes và backend/src/server.js.")

    bc.h2("3.11. Các luồng xử lý tiêu biểu")

    bc.h3("3.11.1. Luồng tạo sự kiện")
    bc.figure("3.4")
    bc.para("Thứ tự sáu bước được chọn có chủ đích: MongoDB ghi trước vì đó là nguồn sự thật; cache bị xoá "
            "ngay sau khi ghi để lần đọc kế tiếp thấy dữ liệu mới; đồ thị và hàng đợi cập nhật sau cùng vì "
            "chúng là hệ dẫn xuất. Đổi thứ tự này sẽ dẫn đến hai vấn đề: nếu đẩy nhắc nhở trước khi ghi "
            "MongoDB, cron có thể bắn nhắc cho một sự kiện không tồn tại; nếu xoá cache sau khi đẩy hàng đợi, "
            "trong khoảng thời gian giữa hai bước người dùng vẫn thấy dữ liệu cũ.")
    bc.code(
        "// backend/src/routes/eventRoutes.js (rút gọn)\n"
        "const event = await Event.create({ ...req.body, userId: req.userId });\n"
        "await redisService.invalidateEvents(req.userId);\n"
        "await scheduleEventReminders(event);\n"
        "await graphService.upsertEvent({ id: String(event._id), userId: event.userId, ... });\n"
        "for (const tag of event.tags || []) {\n"
        "  await graphService.upsertTag(tag);\n"
        "  await graphService.linkEventTag(String(event._id), tag);\n"
        "}\n"
        "await logActivity({ userId: req.userId, action: 'create_event', targetId: String(event._id) });\n"
        "res.status(201).json(event);")
    bc.para("Cần nhấn mạnh rằng chuỗi await này không phải một giao dịch. Nếu bước đồng bộ đồ thị ném lỗi, "
            "tài liệu trong MongoDB đã tồn tại nhưng client nhận mã 500. Phiên bản đầu từng gặp đúng tình "
            "huống này do truyền sai tên tham số; sau khi sửa, kiểm thử T8 trả 201, nhưng rủi ro lệch dữ liệu "
            "giữa hai hệ vẫn còn vì chưa có cơ chế bù trừ.")

    bc.h3("3.11.2. Luồng xử lý nhắc nhở")
    bc.figure("3.5")
    bc.para("Cron chạy mỗi phút và dùng khoá phân tán để bảo đảm chỉ một tiến trình xử lý tại một thời điểm. "
            "Nội dung nhắc được lưu ở khoá riêng và có thời hạn bảy ngày, nên hàng đợi chỉ cần giữ mã và thời "
            "điểm. Khi xử lý xong, phần tử bị xoá khỏi sorted set và khoá nội dung cũng bị xoá. Nhánh lỗi là "
            "phần quan trọng nhất về mặt kỹ thuật: nếu nội dung nhắc thiếu mã người dùng hoặc không phân tích "
            "được, phần tử được loại khỏi hàng đợi kèm một dòng cảnh báo thay vì thử lại vô hạn.")

    bc.h3("3.11.3. Luồng hoàn thành sự kiện và cộng điểm")
    bc.para("Khi người dùng đánh dấu hoàn thành, sự kiện chuyển trạng thái done, điểm được cộng vào bảng xếp "
            "hạng theo mức ưu tiên (cao 15, trung bình 10, thấp 5), và một dòng nhật ký được ghi. Thao tác này "
            "phải idempotent: gọi lại nhiều lần chỉ được cộng điểm một lần. Câu lệnh cập nhật vì vậy chỉ khớp "
            "khi trạng thái hiện tại khác done; nếu sự kiện đã hoàn thành, hệ thống trả lại bản ghi cũ kèm cờ "
            "alreadyDone và không cộng điểm. Kiểm thử T11 xác nhận điểm chỉ tăng một lần khi gọi hai lần.")

    bc.h3("3.11.4. Luồng đọc có cache")
    bc.para("Khi người dùng mở trang lịch trình, backend kiểm tra xem yêu cầu có bộ lọc nào không. Nếu không "
            "có bộ lọc, hệ thống đọc cache Redis; nếu có, hệ thống bỏ qua cache để tránh phải quản lý nhiều "
            "biến thể. Kết quả trả về kèm trường source cho biết dữ liệu đến từ mongodb hay redis-cache. Nhãn "
            "này không chỉ để giao diện hiển thị mà còn là bằng chứng quan sát được của cơ chế cache, và được "
            "dùng trực tiếp trong phần kiểm thử ở mục 5.4.")
