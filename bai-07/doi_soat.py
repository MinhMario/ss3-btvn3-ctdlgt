"""Nghiệp vụ đối soát giao dịch cuối ngày giữa hệ thống cổng thanh toán VNPAY và sao kê ngân hàng.

Mỗi giao dịch là một list: [mã giao dịch, số tiền (đồng)]. Trong mỗi sổ, mã không trùng nhau;
thứ tự trong sổ là thứ tự ghi nhận, không xếp theo mã.
"""
import timeit

SAMPLE_SYSTEM = [["VP1001", 150000], ["VP1002", 2300000], ["VP1003", 89000], ["VP1005", 560000], ["VP1006", 1200000]]
SAMPLE_BANK = [["VP1006", 1200000], ["VP1001", 150000], ["VP1003", 98000], ["VP1004", 45000], ["VP1002", 2300000]]


def make_books():
    """Có sẵn. Trả về (bản sao sổ hệ thống, bản sao sao kê ngân hàng)."""
    return [tx[:] for tx in SAMPLE_SYSTEM], [tx[:] for tx in SAMPLE_BANK]


def make_big_books(n):
    """Có sẵn. Hai sổ giả lập khoảng n giao dịch, có vài giao dịch thiếu và lệch tiền, thứ tự xáo trộn."""
    system = [[f"VP{(k * 7919) % (n + 17):07d}", 10000 + k] for k in range(n)]
    bank = [[code, amount + (1 if k % 97 == 0 else 0)] for k, (code, amount) in enumerate(system) if k % 50]
    bank.reverse()
    return system, bank


def money(amount):
    """Có sẵn. 2300000 -> "2.300.000đ"."""
    return f"{amount:,}".replace(",", ".") + "đ"


def add_tx(book, code_text, amount_text):
    """Thêm giao dịch vào cuối sổ, trả về giao dịch. Lỗi (sổ giữ nguyên):
    "Mã giao dịch phải gồm VP và 4 chữ số trở lên", "Mã <MÃ> đã có trong sổ", "Số tiền phải là số nguyên dương"."""
    code = code_text.strip().upper()
    if len(code) < 6 or not code.startswith("VP") or not code[2:].isdigit():
        raise ValueError("Mã giao dịch phải gồm VP và 4 chữ số trở lên")

    for tx in book:
        if tx[0].upper() == code:
            raise ValueError(f"Mã {code} đã có trong sổ")

    amount_str = amount_text.strip()
    if not amount_str.isdigit() or int(amount_str) == 0:
        raise ValueError("Số tiền phải là số nguyên dương")

    new_tx = [code, int(amount_str)]
    book.append(new_tx)
    return new_tx


def summary(book):
    """(số giao dịch, tổng tiền)."""
    total_amount = 0
    for tx in book:
        total_amount += tx[1]
    return len(book), total_amount


def reconcile_v1(system, bank):
    """Giải pháp 1. Trả về bộ (mã chỉ có ở hệ thống, mã chỉ có ở ngân hàng, list bộ (mã, tiền hệ thống, tiền ngân hàng)
    của các giao dịch lệch tiền); ba list đều xếp tăng dần theo mã; không làm đổi system, bank."""
    only_system = []
    only_bank = []
    mismatched = []

    # Duyệt từng giao dịch ở hệ thống và tìm tuyến tính trong sao kê ngân hàng
    for sys_code, sys_amount in system:
        found = False
        for bank_code, bank_amount in bank:
            if bank_code == sys_code:
                found = True
                if sys_amount != bank_amount:
                    mismatched.append((sys_code, sys_amount, bank_amount))
                break
        if not found:
            only_system.append(sys_code)

    # Duyệt từng giao dịch ở ngân hàng và tìm tuyến tính trong sổ hệ thống
    for bank_code, _ in bank:
        found = False
        for sys_code, _ in system:
            if sys_code == bank_code:
                found = True
                break
        if not found:
            only_bank.append(bank_code)

    only_system.sort()
    only_bank.sort()
    mismatched.sort(key=lambda item: item[0])
    return only_system, only_bank, mismatched


def reconcile_v2(system, bank):
    """Giải pháp 2: cùng đầu ra với reconcile_v1, cách làm khác và nhanh hơn rõ rệt khi sổ lớn."""
    # Sắp xếp bản sao hai sổ theo mã giao dịch để không làm đổi dữ liệu gốc
    sorted_system = sorted(system, key=lambda tx: tx[0])
    sorted_bank = sorted(bank, key=lambda tx: tx[0])

    only_system = []
    only_bank = []
    mismatched = []

    # Kỹ thuật hai con trỏ duyệt đồng thời hai danh sách đã sắp xếp
    i = 0
    j = 0
    n_sys = len(sorted_system)
    n_bank = len(sorted_bank)

    while i < n_sys and j < n_bank:
        sys_code, sys_amount = sorted_system[i]
        bank_code, bank_amount = sorted_bank[j]

        if sys_code < bank_code:
            only_system.append(sys_code)
            i += 1
        elif sys_code > bank_code:
            only_bank.append(bank_code)
            j += 1
        else:
            if sys_amount != bank_amount:
                mismatched.append((sys_code, sys_amount, bank_amount))
            i += 1
            j += 1

    # Thu gom các phần tử còn lại ở một trong hai sổ
    while i < n_sys:
        only_system.append(sorted_system[i][0])
        i += 1

    while j < n_bank:
        only_bank.append(sorted_bank[j][0])
        j += 1

    return only_system, only_bank, mismatched


def benchmark(sizes, number=1):
    """Với từng n trong sizes, trên make_big_books(n): đo bằng timeit thời gian một lần reconcile_v1 và reconcile_v2 (ms).
    Trả về list bộ (n, ms giải pháp 1, ms giải pháp 2)."""
    results = []
    for n in sizes:
        system_big, bank_big = make_big_books(n)
        v1_ms = timeit.timeit(lambda: reconcile_v1(system_big, bank_big), number=number) * 1000 / number
        v2_ms = timeit.timeit(lambda: reconcile_v2(system_big, bank_big), number=number) * 1000 / number
        results.append((n, v1_ms, v2_ms))
    return results
