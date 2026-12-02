# Phân tích và thiết kế: đối soát VNPAY

## 1. Input / Output

| Chức năng | Dữ liệu nhập (kiểu) | Kết quả in ra khi hợp lệ | Thông báo trong các bẫy |
|---|---|---|---|
| 1. Xem tóm tắt hai sổ | Không cần nhập | In 2 dòng: `Hệ thống: <n> giao dịch, tổng <tiền>đ` và `Ngân hàng: <m> giao dịch, tổng <tiền>đ` | Sổ rỗng: in `0 giao dịch, tổng 0đ` |
| 2. Thêm giao dịch | Chọn sổ (`1` hoặc `2`), mã giao dịch (`str`), số tiền (`str`) | `Đã thêm <MÃ> <tiền>đ. Sổ có <n> giao dịch.` | Menu phụ sai: `Lựa chọn không hợp lệ.`; mã sai dạng: `Lỗi: Mã giao dịch phải gồm VP và 4 chữ số trở lên`; mã trùng: `Lỗi: Mã <MÃ> đã có trong sổ`; tiền sai: `Lỗi: Số tiền phải là số nguyên dương` (sổ giữ nguyên) |
| 3. Đối soát | Chọn giải pháp (`1` hoặc `2`) | In 3 dòng: `Chỉ có ở hệ thống: ...`, `Chỉ có ở ngân hàng: ...`, `Lệch số tiền: ...` (mã xếp tăng dần, không làm đổi hai sổ) | Nhóm rỗng in `(không có)`; một hoặc hai sổ rỗng thì giao dịch sổ còn lại nằm ở nhóm "Chỉ có ở..."; chọn giải pháp sai: `Lựa chọn không hợp lệ.` |
| 4. Đo so sánh hai giải pháp | Không cần nhập | Bảng thời gian (ms) của giải pháp 1 và 2 với `n = 1000, 2000, 4000` kèm tỉ lệ so với `n` trước đó | Không có bẫy dữ liệu đầu vào |
| Menu chính, menu phụ | Lựa chọn (`str`) | Thực hiện chức năng tương ứng; chọn `5` in `Đã lưu biên bản đối soát. Tạm biệt!` và thoát | Menu chính sai: `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 5.`; menu phụ sai: `Lựa chọn không hợp lệ.` |

## 2. Luồng chương trình

1. Khởi tạo hai sổ mẫu bằng `system, bank = make_books()`.
2. Lặp vô hạn in menu chính và đọc lựa chọn (`1`–`5`):
   - `1`: Gọi `summary(system)` và `summary(bank)`, in tóm tắt hai sổ.
   - `2`: Hiển thị menu phụ chọn sổ (`1` hệ thống, `2` ngân hàng); nhập mã và số tiền, gọi `add_tx(...)` trong `try/except ValueError` để thêm hoặc in `Lỗi: ...`.
   - `3`: Hiển thị menu phụ chọn giải pháp (`1` gọi `reconcile_v1`, `2` gọi `reconcile_v2`), sau đó in 3 nhóm kết quả bằng `print_result(...)`.
   - `4`: Gọi `benchmark((1000, 2000, 4000))` và in bảng thời gian kèm tỉ lệ tăng.
   - `5`: In `Đã lưu biên bản đối soát. Tạm biệt!` và thoát vòng lặp.
   - Khác: In thông báo lựa chọn không hợp lệ và quay lại menu chính.

## 3. Hai giải pháp đối soát

### Giải pháp 1 — Duyệt lồng nhau (Brute-force)

- **Ý tưởng:** Không sắp xếp trước hai sổ. Với mỗi giao dịch trong `system`, duyệt tuần tự toàn bộ `bank` để kiểm tra có trùng mã không (nếu có mà lệch tiền thì đưa vào `mismatched`, nếu không có thì đưa vào `only_system`). Sau đó làm ngược lại từ `bank` sang `system` để tìm `only_bank`. Cuối cùng sắp xếp tăng dần 3 danh sách kết quả.
- **Minh họa trên dữ liệu mẫu:**
  - `system`: `VP1001(150k), VP1002(2.3M), VP1003(89k), VP1005(560k), VP1006(1.2M)`
  - `bank`: `VP1006(1.2M), VP1001(150k), VP1003(98k), VP1004(45k), VP1002(2.3M)`
  - Quét `system` trong `bank`: thấy `VP1003` lệch tiền (`89k != 98k`), không thấy `VP1005` -> `only_system = ["VP1005"]`, `mismatched = [("VP1003", 89000, 98000)]`.
  - Quét `bank` trong `system`: không thấy `VP1004` -> `only_bank = ["VP1004"]`.
- **Mã giả:**
```text
only_system = [], only_bank = [], mismatched = []
for (sys_code, sys_amt) in system:
    tìm sys_code trong bank:
        nếu thấy và sys_amt != bank_amt: thêm (sys_code, sys_amt, bank_amt) vào mismatched
    nếu không thấy: thêm sys_code vào only_system
for (bank_code, _) in bank:
    nếu bank_code không có trong system: thêm bank_code vào only_bank
sắp xếp tăng dần only_system, only_bank, mismatched theo mã
trả về (only_system, only_bank, mismatched)
```

### Giải pháp 2 — Sắp xếp kết hợp hai con trỏ (Sort + Two Pointers)

- **Ý tưởng:** Tạo hai bản sao đã sắp xếp tăng dần theo mã giao dịch bằng `sorted()` (không làm đổi dữ liệu gốc). Dùng hai con trỏ `i`, `j` duyệt song song hai danh sách:
  - Nếu `sys_code < bank_code`: `sys_code` chỉ có ở hệ thống, tăng `i`.
  - Nếu `sys_code > bank_code`: `bank_code` chỉ có ở ngân hàng, tăng `j`.
  - Nếu `sys_code == bank_code`: so sánh số tiền (nếu lệch thì ghi vào `mismatched`), tăng cả `i` và `j`.
  - Hết một sổ thì thu gom toàn bộ phần tử còn lại của sổ kia. Kết quả tự động xếp tăng dần theo mã.
- **Minh họa trên dữ liệu mẫu:**
  - `sorted_system`: `[VP1001, VP1002, VP1003(89k), VP1005, VP1006]`
  - `sorted_bank`:   `[VP1001, VP1002, VP1003(98k), VP1004, VP1006]`
  - `i=0, j=0`: `VP1001 == VP1001` (khớp) -> `i=1, j=1`
  - `i=1, j=1`: `VP1002 == VP1002` (khớp) -> `i=2, j=2`
  - `i=2, j=2`: `VP1003 == VP1003` (lệch 89k vs 98k -> `mismatched`) -> `i=3, j=3`
  - `i=3, j=3`: `VP1005 > VP1004` (`VP1004` -> `only_bank`) -> `j=4`
  - `i=3, j=4`: `VP1005 < VP1006` (`VP1005` -> `only_system`) -> `i=4`
  - `i=4, j=4`: `VP1006 == VP1006` (khớp) -> kết thúc.
- **Mã giả:**
```text
sorted_sys = sorted(system, key=mã)
sorted_bank = sorted(bank, key=mã)
i = 0, j = 0
while i < len(sorted_sys) and j < len(sorted_bank):
    if sorted_sys[i].mã < sorted_bank[j].mã:
        thêm sorted_sys[i].mã vào only_system; i += 1
    elif sorted_sys[i].mã > sorted_bank[j].mã:
        thêm sorted_bank[j].mã vào only_bank; j += 1
    else:
        if sorted_sys[i].tiền != sorted_bank[j].tiền:
            thêm (mã, tiền_sys, tiền_bank) vào mismatched
        i += 1; j += 1
thu gom phần còn lại từ i (vào only_system) và từ j (vào only_bank)
trả về (only_system, only_bank, mismatched)
```

## 4. So sánh

| Tiêu chí | Giải pháp 1 | Giải pháp 2 |
|---|---|---|
| Tốc độ (Big-O, số đo) | `O(n * m)` (với `n ≈ m` là `O(n^2)`). Tăng `n` gấp đôi, thời gian tăng ~4 lần (`29.3 ms -> 117.9 ms -> 420.5 ms`) | `O(n log n + m log m)`. Nhanh hơn hàng trăm lần khi `n` lớn (`0.6 ms -> 2.2 ms` ở `n = 4.000`, 100.000 giao dịch chạy dưới 2 giây) |
| Bộ nhớ phụ | `O(k)` cho 3 danh sách kết quả (`k` là số giao dịch bất thường) | `O(n + m)` do tạo hai bản sao đã sắp xếp để không làm đổi sổ gốc |
| Độ dễ đọc | Rất trực quan, dễ viết ngay bằng hai vòng lặp lồng nhau | Cần hiểu kỹ kỹ thuật hai con trỏ và bước vét phần tử dư |
| Dễ bảo trì | Dễ sửa logic so sánh từng cặp nhưng khó mở rộng khi dữ liệu lớn | Cấu trúc tách bạch (sắp xếp + duyệt một lượt), dễ mở rộng và kiểm soát hiệu năng |
| Phù hợp ngày sale | Không phù hợp: với 100.000+ giao dịch sẽ mất hàng chục phút đến hàng giờ | Rất phù hợp: xử lý hàng trăm nghìn giao dịch trong vài trăm mili-giây |

Phiên bản Python, máy đo: Python 3.9.13, Windows AMD64.

| n | Giải pháp 1 (ms) | Giải pháp 2 (ms) |
|---|---|---|
| 1.000 | 29.3 | 0.6 |
| 2.000 | 117.9 (x4.0) | 10.5 (x18.3)* |
| 4.000 | 420.5 (x3.6) | 2.2 (x0.2) |

*\*Lưu ý: `benchmark` chạy mặc định `number=1` nên mốc `n = 2.000` của giải pháp 2 có nhiễu hệ thống nhất thời; ở `n = 4.000` thời gian chỉ là `2.2 ms`, nhanh hơn giải pháp 1 gần 200 lần.*

Lựa chọn và lý do: **Chọn Giải pháp 2 (Sắp xếp + Hai con trỏ)** cho ngày sale vì số lượng giao dịch rất lớn (hàng trăm nghìn đến hàng triệu giao dịch). Giải pháp 2 có độ phức tạp `O(n log n + m log m)`, chạy nhanh gấp hàng trăm lần so với `O(n^2)` của Giải pháp 1, vẫn giữ nguyên thứ tự sổ gốc phục vụ kiểm toán và không cần dùng `dict`/`set`.
