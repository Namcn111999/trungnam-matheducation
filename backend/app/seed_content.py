"""Nội dung thật: mục lục SGK Toán (Kết nối tri thức, tập 1) lớp 6–9, tóm tắt lý thuyết và bài luyện tập
(đề + lời giải do Trung Nam biên soạn, không sao chép đề SGK)."""

# Mỗi bài: (tiêu đề, tóm tắt lý thuyết, [(đề, gợi ý, lời giải), ...])
BOOKS = {
    6: {
        "title": "Toán 6 – Tập 1",
        "chapters": [
            ("Chương I. Tập hợp các số tự nhiên", [
                ("Bài 1. Tập hợp", "Tập hợp được kí hiệu bằng chữ in hoa. Có hai cách viết: **liệt kê** các phần tử, ví dụ $A=\\{0;1;2;3\\}$, hoặc **chỉ ra tính chất đặc trưng**, ví dụ $A=\\{x\\in\\mathbb N \\mid x<4\\}$. Kí hiệu $a\\in A$ đọc là “$a$ thuộc $A$”.", [
                    ("Viết tập hợp $M$ các số tự nhiên lớn hơn $5$ và không vượt quá $10$ bằng hai cách.", "“Không vượt quá 10” nghĩa là $\\le 10$.", "Cách 1 (liệt kê): $M=\\{6;7;8;9;10\\}$.\n\nCách 2 (tính chất đặc trưng): $M=\\{x\\in\\mathbb N \\mid 5<x\\le 10\\}$."),
                    ("Cho $B=\\{\\text{các chữ cái trong từ “TOÁN HỌC”}\\}$. Liệt kê các phần tử của $B$ (bỏ dấu).", "Mỗi phần tử chỉ viết một lần.", "Các chữ cái: T, O, A, N, H, O, C. Chữ O lặp lại nên chỉ viết một lần: $B=\\{T;O;A;N;H;C\\}$, gồm $6$ phần tử."),
                ]),
                ("Bài 2. Cách ghi số tự nhiên", "Hệ thập phân dùng 10 chữ số $0,1,\\dots,9$; giá trị mỗi chữ số phụ thuộc vị trí. Số La Mã dùng các kí hiệu $I=1,\\ V=5,\\ X=10$ và quy tắc ghép, ví dụ $IV=4,\\ IX=9$.", [
                    ("Viết số $\\overline{abcd}$ dưới dạng tổng giá trị các chữ số, áp dụng cho số $5\\,207$.", None, "$\\overline{abcd}=a\\cdot1000+b\\cdot100+c\\cdot10+d$.\n\n$5\\,207=5\\cdot1000+2\\cdot100+0\\cdot10+7$."),
                    ("Đọc các số La Mã: $XIV$, $XIX$, $XXVI$.", "Kí hiệu nhỏ đứng trước kí hiệu lớn thì trừ đi.", "$XIV=10+4=14$; $XIX=10+9=19$; $XXVI=20+6=26$."),
                ]),
                ("Bài 3. Thứ tự trong tập hợp các số tự nhiên", "Với hai số tự nhiên khác nhau, luôn có một số nhỏ hơn số kia. Nếu $a<b$ và $b<c$ thì $a<c$ (tính chất bắc cầu). Mỗi số tự nhiên có đúng một số liền sau.", [
                    ("Tìm các số tự nhiên $x$ thỏa mãn $12\\le x<16$.", None, "$x\\in\\{12;13;14;15\\}$."),
                ]),
                ("Bài 4. Phép cộng và phép trừ số tự nhiên", "Phép cộng có tính chất giao hoán, kết hợp: $a+b=b+a$, $(a+b)+c=a+(b+c)$. Phép trừ $a-b$ chỉ thực hiện được trong $\\mathbb N$ khi $a\\ge b$.", [
                    ("Tính nhanh: $135+360+65+40$.", "Nhóm các số có tổng tròn trăm.", "$135+360+65+40=(135+65)+(360+40)=200+400=600$."),
                    ("Tìm $x$ biết $x-47=128$.", None, "$x=128+47=175$."),
                ]),
                ("Bài 5. Phép nhân và phép chia số tự nhiên", "Phép nhân có tính chất giao hoán, kết hợp và phân phối với phép cộng: $a(b+c)=ab+ac$. Phép chia có dư: $a=b\\cdot q+r$ với $0\\le r<b$.", [
                    ("Tính nhanh: $25\\cdot 37\\cdot 4$.", None, "$25\\cdot37\\cdot4=(25\\cdot4)\\cdot37=100\\cdot37=3\\,700$."),
                    ("Tính: $47\\cdot 101$.", "Viết $101=100+1$.", "$47\\cdot101=47\\cdot100+47\\cdot1=4\\,700+47=4\\,747$."),
                ]),
                ("Bài 6. Lũy thừa với số mũ tự nhiên", "$a^n=\\underbrace{a\\cdot a\\cdots a}_{n}$. Quy ước $a^1=a$, $a^0=1\\ (a\\ne0)$. Nhân, chia hai lũy thừa cùng cơ số: $a^m\\cdot a^n=a^{m+n}$, $a^m:a^n=a^{m-n}\\ (m\\ge n)$.", [
                    ("Viết kết quả dưới dạng một lũy thừa: a) $3^4\\cdot3^5$; b) $7^9:7^6$.", None, "a) $3^4\\cdot3^5=3^{4+5}=3^9$.\n\nb) $7^9:7^6=7^{9-6}=7^3$."),
                    ("Tìm $n\\in\\mathbb N$ biết $2^n=64$.", None, "$64=2^6$ nên $n=6$."),
                ]),
                ("Bài 7. Thứ tự thực hiện các phép tính", "Không có ngoặc: lũy thừa → nhân, chia → cộng, trừ. Có ngoặc: $( )\\to[\\ ]\\to\\{\\ \\}$.", [
                    ("Tính: $5\\cdot 2^3-18:3^2$.", None, "$5\\cdot8-18:9=40-2=38$."),
                    ("Tính: $80-[130-(12-4)^2]$.", None, "$(12-4)^2=8^2=64$; $130-64=66$; $80-66=14$."),
                ]),
            ]),
            ("Chương II. Tính chia hết trong tập hợp các số tự nhiên", [
                ("Bài 8. Quan hệ chia hết và tính chất", "$a\\ \\vdots\\ b$ nếu có $q$ để $a=bq$. Nếu $a\\ \\vdots\\ m$ và $b\\ \\vdots\\ m$ thì $(a\\pm b)\\ \\vdots\\ m$.", [
                    ("Không tính, xét xem $84+56$ có chia hết cho $7$ không.", None, "$84=7\\cdot12$ và $56=7\\cdot8$ đều chia hết cho $7$ nên $84+56$ chia hết cho $7$."),
                ]),
                ("Bài 9. Dấu hiệu chia hết", "Chia hết cho 2: chữ số tận cùng chẵn. Cho 5: tận cùng 0 hoặc 5. Cho 3 (cho 9): tổng các chữ số chia hết cho 3 (cho 9).", [
                    ("Tìm chữ số $*$ để $\\overline{37*}$ chia hết cho cả $2$ và $5$.", "Chia hết cho cả 2 và 5 thì tận cùng là 0.", "$* = 0$, ta được số $370$."),
                    ("Số $4\\,725$ có chia hết cho $9$ không?", None, "Tổng các chữ số $4+7+2+5=18$ chia hết cho $9$ nên $4\\,725\\ \\vdots\\ 9$."),
                ]),
                ("Bài 10. Số nguyên tố", "Số nguyên tố là số tự nhiên lớn hơn 1 chỉ có hai ước là 1 và chính nó. Mọi hợp số đều phân tích được thành tích các thừa số nguyên tố.", [
                    ("Phân tích $360$ ra thừa số nguyên tố.", "Chia lần lượt cho 2, 3, 5.", "$360=2\\cdot180=2^2\\cdot90=2^3\\cdot45=2^3\\cdot3^2\\cdot5$."),
                ]),
                ("Bài 11. Ước chung. Ước chung lớn nhất", "Tìm ƯCLN: phân tích ra thừa số nguyên tố, chọn thừa số **chung**, lấy số mũ **nhỏ nhất**.", [
                    ("Tìm $\\text{ƯCLN}(48, 72)$.", None, "$48=2^4\\cdot3$, $72=2^3\\cdot3^2$. ƯCLN $=2^3\\cdot3=24$."),
                    ("Có 48 quyển vở và 72 bút chì chia đều vào các phần quà, mỗi phần có cả vở và bút. Chia được nhiều nhất bao nhiêu phần?", None, "Số phần quà lớn nhất là $\\text{ƯCLN}(48,72)=24$. Mỗi phần có $2$ vở và $3$ bút."),
                ]),
                ("Bài 12. Bội chung. Bội chung nhỏ nhất", "Tìm BCNN: phân tích ra thừa số nguyên tố, chọn thừa số **chung và riêng**, lấy số mũ **lớn nhất**.", [
                    ("Tìm $\\text{BCNN}(12, 18)$.", None, "$12=2^2\\cdot3$, $18=2\\cdot3^2$. BCNN $=2^2\\cdot3^2=36$."),
                ]),
            ]),
        ],
    },
    7: {
        "title": "Toán 7 – Tập 1",
        "chapters": [
            ("Chương I. Số hữu tỉ", [
                ("Bài 1. Tập hợp các số hữu tỉ", "Số hữu tỉ là số viết được dưới dạng $\\dfrac ab$ với $a,b\\in\\mathbb Z,\\ b\\ne0$. Tập hợp số hữu tỉ kí hiệu $\\mathbb Q$. Số đối của $x$ là $-x$.", [
                    ("Sắp xếp theo thứ tự tăng dần: $-\\dfrac12;\\ 0{,}3;\\ -0{,}75;\\ \\dfrac25$.", "Đổi hết ra số thập phân.", "$-\\dfrac12=-0{,}5$; $\\dfrac25=0{,}4$. Thứ tự tăng dần: $-0{,}75<-\\dfrac12<0{,}3<\\dfrac25$."),
                ]),
                ("Bài 2. Cộng, trừ, nhân, chia số hữu tỉ", "Đưa về phân số cùng mẫu dương rồi cộng, trừ. $\\dfrac ab\\cdot\\dfrac cd=\\dfrac{ac}{bd}$, $\\dfrac ab:\\dfrac cd=\\dfrac ab\\cdot\\dfrac dc$.", [
                    ("Tính: $\\dfrac{-2}{3}+\\dfrac{5}{6}$.", None, "$\\dfrac{-4}{6}+\\dfrac56=\\dfrac16$."),
                    ("Tính: $\\left(-\\dfrac34\\right):\\dfrac{9}{8}$.", None, "$-\\dfrac34\\cdot\\dfrac89=-\\dfrac{24}{36}=-\\dfrac23$."),
                ]),
                ("Bài 3. Lũy thừa với số mũ tự nhiên của một số hữu tỉ", "$x^m\\cdot x^n=x^{m+n}$, $(x^m)^n=x^{mn}$, $\\left(\\dfrac ab\\right)^n=\\dfrac{a^n}{b^n}$.", [
                    ("Tính: $\\left(-\\dfrac12\\right)^3$.", None, "$\\left(-\\dfrac12\\right)^3=-\\dfrac{1}{8}$."),
                    ("Viết dưới dạng lũy thừa của $2$: $8^3\\cdot 4^2$.", None, "$8^3\\cdot4^2=(2^3)^3\\cdot(2^2)^2=2^9\\cdot2^4=2^{13}$."),
                ]),
                ("Bài 4. Thứ tự thực hiện các phép tính. Quy tắc chuyển vế", "Khi chuyển một hạng tử từ vế này sang vế kia của đẳng thức, ta phải đổi dấu hạng tử đó.", [
                    ("Tìm $x$ biết $x+\\dfrac23=\\dfrac14$.", None, "$x=\\dfrac14-\\dfrac23=\\dfrac{3-8}{12}=-\\dfrac{5}{12}$."),
                ]),
            ]),
            ("Chương II. Số thực", [
                ("Bài 5. Làm quen với số thập phân vô hạn tuần hoàn", "Phân số tối giản có mẫu dương chỉ chứa thừa số nguyên tố 2 và 5 viết được thành số thập phân hữu hạn; ngược lại là vô hạn tuần hoàn, ví dụ $\\dfrac13=0{,}(3)$.", [
                    ("Viết $\\dfrac{5}{11}$ dưới dạng số thập phân.", None, "$5:11=0{,}4545\\ldots=0{,}(45)$."),
                ]),
                ("Bài 6. Số vô tỉ. Căn bậc hai số học", "Căn bậc hai số học của $a\\ge0$ là số $x\\ge0$ sao cho $x^2=a$, kí hiệu $\\sqrt a$. Số vô tỉ là số thập phân vô hạn không tuần hoàn, ví dụ $\\sqrt2$.", [
                    ("Tính: $\\sqrt{81}-\\sqrt{0{,}36}$.", None, "$9-0{,}6=8{,}4$."),
                ]),
                ("Bài 7. Tập hợp các số thực", "Số hữu tỉ và số vô tỉ gọi chung là số thực, kí hiệu $\\mathbb R$. Giá trị tuyệt đối: $|x|=x$ nếu $x\\ge0$, $|x|=-x$ nếu $x<0$.", [
                    ("Tìm $x$ biết $|x|=3{,}5$.", None, "$x=3{,}5$ hoặc $x=-3{,}5$."),
                ]),
            ]),
            ("Chương III. Góc và đường thẳng song song", [
                ("Bài 8. Góc ở vị trí đặc biệt. Tia phân giác của một góc", "Hai góc kề bù có tổng $180^\\circ$. Hai góc đối đỉnh thì bằng nhau. Tia phân giác chia góc thành hai góc bằng nhau.", [
                    ("Cho $\\widehat{xOy}=130^\\circ$, $\\widehat{yOz}$ kề bù với $\\widehat{xOy}$. Tính $\\widehat{yOz}$.", None, "$\\widehat{yOz}=180^\\circ-130^\\circ=50^\\circ$."),
                ]),
                ("Bài 9. Hai đường thẳng song song và dấu hiệu nhận biết", "Nếu một đường thẳng cắt hai đường thẳng và tạo ra một cặp góc so le trong (hoặc đồng vị) bằng nhau thì hai đường thẳng đó song song.", []),
                ("Bài 10. Tiên đề Euclid. Tính chất của hai đường thẳng song song", "Qua một điểm ở ngoài một đường thẳng chỉ có một đường thẳng song song với đường thẳng đó.", []),
                ("Bài 11. Định lí và chứng minh định lí", "Định lí gồm giả thiết (GT) và kết luận (KL). Chứng minh là dùng lập luận suy ra KL từ GT.", []),
            ]),
            ("Chương IV. Tam giác bằng nhau", [
                ("Bài 12. Tổng các góc trong một tam giác", "Tổng ba góc của một tam giác bằng $180^\\circ$.", [
                    ("Tam giác $ABC$ có $\\widehat A=65^\\circ$, $\\widehat B=45^\\circ$. Tính $\\widehat C$.", None, "$\\widehat C=180^\\circ-65^\\circ-45^\\circ=70^\\circ$."),
                ]),
                ("Bài 13. Hai tam giác bằng nhau. Trường hợp bằng nhau thứ nhất của tam giác", "Trường hợp cạnh – cạnh – cạnh (c.c.c).", []),
                ("Bài 14. Trường hợp bằng nhau thứ hai và thứ ba của tam giác", "Trường hợp cạnh – góc – cạnh (c.g.c) và góc – cạnh – góc (g.c.g).", []),
                ("Bài 15. Các trường hợp bằng nhau của tam giác vuông", "Hai cạnh góc vuông; cạnh góc vuông – góc nhọn kề; cạnh huyền – góc nhọn; cạnh huyền – cạnh góc vuông.", []),
                ("Bài 16. Tam giác cân. Đường trung trực của đoạn thẳng", "Tam giác cân có hai góc ở đáy bằng nhau. Điểm thuộc đường trung trực của đoạn thẳng thì cách đều hai đầu mút.", []),
            ]),
        ],
    },
    8: {
        "title": "Toán 8 – Tập 1",
        "chapters": [
            ("Chương I. Đa thức", [
                ("Bài 1. Đơn thức", "Đơn thức là biểu thức gồm một số, một biến hoặc tích của các số và biến. Bậc của đơn thức (thu gọn, hệ số khác 0) là tổng số mũ của các biến.", [
                    ("Thu gọn và tìm bậc của đơn thức $3x^2y\\cdot(-2xy^3)$.", None, "$3x^2y\\cdot(-2xy^3)=-6x^3y^4$, bậc $3+4=7$."),
                ]),
                ("Bài 2. Đa thức", "Đa thức là tổng của những đơn thức. Bậc của đa thức thu gọn là bậc cao nhất của các hạng tử.", [
                    ("Thu gọn $P=2x^2y-3xy+5x^2y+xy$ và tìm bậc.", None, "$P=7x^2y-2xy$, bậc $3$."),
                ]),
                ("Bài 3. Phép cộng và phép trừ đa thức", "Bỏ ngoặc (đổi dấu nếu trước ngoặc có dấu trừ) rồi thu gọn các hạng tử đồng dạng.", [
                    ("Cho $A=x^2-2xy+3$, $B=2x^2+xy-1$. Tính $A-B$.", None, "$A-B=x^2-2xy+3-2x^2-xy+1=-x^2-3xy+4$."),
                ]),
                ("Bài 4. Phép nhân đa thức", "$A(B+C)=AB+AC$; nhân đa thức với đa thức: nhân mỗi hạng tử của đa thức này với từng hạng tử của đa thức kia.", [
                    ("Tính $(x+3)(x-5)$.", None, "$x^2-5x+3x-15=x^2-2x-15$."),
                ]),
                ("Bài 5. Phép chia đa thức cho đơn thức", "Chia từng hạng tử của đa thức cho đơn thức rồi cộng các kết quả.", [
                    ("Tính $(12x^3y^2-6x^2y):3x^2y$.", None, "$4xy-2$."),
                ]),
            ]),
            ("Chương II. Hằng đẳng thức đáng nhớ và ứng dụng", [
                ("Bài 6. Hiệu hai bình phương. Bình phương của một tổng hay một hiệu", "$a^2-b^2=(a-b)(a+b)$; $(a\\pm b)^2=a^2\\pm2ab+b^2$.", [
                    ("Tính nhanh $103^2$.", None, "$103^2=(100+3)^2=10\\,000+600+9=10\\,609$."),
                    ("Tính nhanh $47\\cdot53$.", None, "$47\\cdot53=(50-3)(50+3)=2\\,500-9=2\\,491$."),
                ]),
                ("Bài 7. Lập phương của một tổng. Lập phương của một hiệu", "$(a\\pm b)^3=a^3\\pm3a^2b+3ab^2\\pm b^3$.", [
                    ("Khai triển $(x-2)^3$.", None, "$x^3-6x^2+12x-8$."),
                ]),
                ("Bài 8. Tổng và hiệu hai lập phương", "$a^3+b^3=(a+b)(a^2-ab+b^2)$; $a^3-b^3=(a-b)(a^2+ab+b^2)$.", []),
                ("Bài 9. Phân tích đa thức thành nhân tử", "Các phương pháp: đặt nhân tử chung, dùng hằng đẳng thức, nhóm hạng tử.", [
                    ("Phân tích thành nhân tử: $x^2-6x+9-y^2$.", "Nhóm ba hạng tử đầu.", "$(x-3)^2-y^2=(x-3-y)(x-3+y)$."),
                ]),
            ]),
            ("Chương III. Tứ giác", [
                ("Bài 10. Tứ giác", "Tổng các góc của một tứ giác bằng $360^\\circ$.", []),
                ("Bài 11. Hình thang cân", "Hình thang cân có hai góc kề một đáy bằng nhau, hai đường chéo bằng nhau.", []),
                ("Bài 12. Hình bình hành", "Hình bình hành có các cạnh đối song song và bằng nhau, hai đường chéo cắt nhau tại trung điểm mỗi đường.", []),
                ("Bài 13. Hình chữ nhật", "Hình chữ nhật là tứ giác có bốn góc vuông; hai đường chéo bằng nhau.", []),
                ("Bài 14. Hình thoi và hình vuông", "Hình thoi có bốn cạnh bằng nhau; hai đường chéo vuông góc. Hình vuông vừa là hình chữ nhật vừa là hình thoi.", []),
            ]),
        ],
    },
    9: {
        "title": "Toán 9 – Tập 1",
        "chapters": [
            ("Chương I. Phương trình và hệ hai phương trình bậc nhất hai ẩn", [
                ("Bài 1. Khái niệm phương trình và hệ hai phương trình bậc nhất hai ẩn", "Phương trình bậc nhất hai ẩn có dạng $ax+by=c$ ($a,b$ không đồng thời bằng 0). Mỗi cặp $(x_0;y_0)$ thỏa mãn là một nghiệm.", [
                    ("Cặp số $(2;-1)$ có là nghiệm của hệ $\\begin{cases}x+y=1\\\\2x-y=5\\end{cases}$ không?", None, "$2+(-1)=1$ ✓ và $2\\cdot2-(-1)=5$ ✓. Vậy $(2;-1)$ là nghiệm của hệ."),
                ]),
                ("Bài 2. Giải hệ hai phương trình bậc nhất hai ẩn", "**Phương pháp thế:** rút một ẩn từ một phương trình rồi thế vào phương trình còn lại. **Phương pháp cộng đại số:** nhân để hệ số của một ẩn đối nhau rồi cộng vế.", [
                    ("Giải hệ $\\begin{cases}x+y=5\\\\2x-y=1\\end{cases}$.", "Cộng hai phương trình để khử $y$.", "Cộng vế: $3x=6\\Rightarrow x=2$. Thay vào $x+y=5$: $y=3$. Nghiệm $(x;y)=(2;3)$."),
                    ("Giải hệ $\\begin{cases}3x+2y=7\\\\x-y=-1\\end{cases}$ bằng phương pháp thế.", None, "Từ PT (2): $x=y-1$. Thế vào (1): $3(y-1)+2y=7\\Rightarrow5y=10\\Rightarrow y=2$, $x=1$. Nghiệm $(1;2)$."),
                ]),
                ("Bài 3. Giải bài toán bằng cách lập hệ phương trình", "Chọn ẩn và điều kiện → lập hệ → giải → đối chiếu điều kiện và trả lời.", [
                    ("Vừa gà vừa chó, bó lại cho tròn, ba mươi sáu con, một trăm chân chẵn. Hỏi có bao nhiêu gà, bao nhiêu chó?", "Gọi số gà là $x$, số chó là $y$.", "$\\begin{cases}x+y=36\\\\2x+4y=100\\end{cases}$. Từ (1): $x=36-y$, thế vào (2): $72-2y+4y=100\\Rightarrow y=14$, $x=22$.\n\nVậy có $22$ con gà và $14$ con chó."),
                ]),
            ]),
            ("Chương II. Phương trình và bất phương trình bậc nhất một ẩn", [
                ("Bài 4. Phương trình quy về phương trình bậc nhất một ẩn", "Phương trình tích $A\\cdot B=0\\Leftrightarrow A=0$ hoặc $B=0$. Phương trình chứa ẩn ở mẫu: tìm điều kiện xác định, quy đồng, khử mẫu.", [
                    ("Giải phương trình $(2x-3)(x+4)=0$.", None, "$2x-3=0\\Rightarrow x=\\dfrac32$ hoặc $x+4=0\\Rightarrow x=-4$."),
                ]),
                ("Bài 5. Bất đẳng thức và tính chất", "Nhân hai vế với số dương giữ chiều, với số âm thì đổi chiều bất đẳng thức.", []),
                ("Bài 6. Bất phương trình bậc nhất một ẩn", "Bất phương trình $ax+b>0$ ($a\\ne0$). Giải bằng quy tắc chuyển vế và quy tắc nhân.", [
                    ("Giải bất phương trình $3x-7<2$.", None, "$3x<9\\Rightarrow x<3$."),
                ]),
            ]),
            ("Chương III. Căn bậc hai và căn bậc ba", [
                ("Bài 7. Căn bậc hai và căn thức bậc hai", "$\\sqrt{A^2}=|A|$. Căn thức $\\sqrt A$ xác định khi $A\\ge0$.", [
                    ("Tìm điều kiện xác định của $\\sqrt{2x-6}$.", None, "$2x-6\\ge0\\Leftrightarrow x\\ge3$."),
                ]),
                ("Bài 8. Khai căn bậc hai với phép nhân và phép chia", "$\\sqrt{AB}=\\sqrt A\\cdot\\sqrt B$ ($A,B\\ge0$); $\\sqrt{\\dfrac AB}=\\dfrac{\\sqrt A}{\\sqrt B}$ ($A\\ge0,B>0$).", [
                    ("Tính $\\sqrt{12}\\cdot\\sqrt{3}$.", None, "$\\sqrt{36}=6$."),
                ]),
                ("Bài 9. Biến đổi đơn giản và rút gọn biểu thức chứa căn thức bậc hai", "Đưa thừa số ra ngoài/vào trong dấu căn, khử mẫu, trục căn thức ở mẫu.", [
                    ("Rút gọn $\\sqrt{50}-\\sqrt{18}+\\sqrt{8}$.", None, "$5\\sqrt2-3\\sqrt2+2\\sqrt2=4\\sqrt2$."),
                    ("Trục căn thức ở mẫu: $\\dfrac{2}{\\sqrt3-1}$.", None, "$\\dfrac{2(\\sqrt3+1)}{(\\sqrt3-1)(\\sqrt3+1)}=\\dfrac{2(\\sqrt3+1)}{2}=\\sqrt3+1$."),
                ]),
                ("Bài 10. Căn bậc ba và căn thức bậc ba", "$\\sqrt[3]{a}=x\\Leftrightarrow x^3=a$; mọi số thực đều có đúng một căn bậc ba.", [
                    ("Tính $\\sqrt[3]{-27}+\\sqrt[3]{64}$.", None, "$-3+4=1$."),
                ]),
            ]),
        ],
    },
}

COURSES = [
    # (lớp, tiêu đề, chủ đề, giá, giá KM, mô tả ngắn, lấy nội dung từ sách lớp, các chương)
    (6, "Toán 6 – Số tự nhiên và tính chia hết", "Nền tảng", 0, None,
     "Học chắc chương I–II Toán 6: tập hợp, lũy thừa, thứ tự phép tính, ƯCLN – BCNN.", 6, [0, 1]),
    (7, "Toán 7 – Số hữu tỉ và số thực", "Nền tảng", 299000, 199000,
     "Bám sát SGK Kết nối tri thức: số hữu tỉ, lũy thừa, căn bậc hai, số thực.", 7, [0, 1]),
    (8, "Toán 8 – Đa thức và hằng đẳng thức", "Nền tảng", 349000, 249000,
     "Thành thạo nhân chia đa thức, 7 hằng đẳng thức đáng nhớ và phân tích nhân tử.", 8, [0, 1]),
    (9, "Ôn thi vào 10 – Hệ phương trình & Căn thức", "Ôn thi vào 10", 499000, 399000,
     "Lộ trình ôn thi vào 10: hệ phương trình, giải bài toán bằng cách lập hệ, rút gọn căn thức.", 9, [0, 2]),
    (9, "Toán 9 – Phương trình và bất phương trình", "Nền tảng", 0, None,
     "Phương trình tích, phương trình chứa ẩn ở mẫu, bất phương trình bậc nhất một ẩn.", 9, [1]),
]

DOCUMENTS = [
    # (tiêu đề, loại, lớp, quyền, giá, mô tả)
    ("Phiếu bài tập Toán 6 – Thứ tự thực hiện phép tính", "Phiếu bài tập", 6, "free", 0, "20 bài luyện tập có đáp số, in được khổ A4."),
    ("Phiếu bài tập Toán 7 – Số hữu tỉ", "Phiếu bài tập", 7, "login", 0, "Cộng trừ nhân chia số hữu tỉ, lũy thừa — kèm đáp án."),
    ("Đề ôn tập giữa kỳ I – Toán 8", "Đề thi", 8, "login", 0, "Đề tự luyện 90 phút, có hướng dẫn chấm."),
    ("Bộ đề thi thử vào 10 – Đại số", "Đề thi", 9, "pro", 0, "Tuyển chọn câu hỏi Đại số thường gặp trong đề thi vào 10."),
    ("Chuyên đề hệ phương trình – bồi dưỡng HSG", "Bồi dưỡng HSG", 9, "paid", 49000, "Các dạng hệ đối xứng, hệ đẳng cấp, phương pháp đặt ẩn phụ."),
    ("Đề cương ôn tập học kỳ I – Toán 10", "Đề cương ôn tập", 10, "free", 0, "Mệnh đề, tập hợp, bất phương trình bậc nhất hai ẩn, hàm số bậc hai."),
]
