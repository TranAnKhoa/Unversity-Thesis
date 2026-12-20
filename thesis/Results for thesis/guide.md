# Thí nghiệm số cho Part II và Part III của thesis

Phiên bản 1.0 · 12/12/2026 · Dùng để giao cho Claude Code chạy trên WS3.

Mục đích: bổ sung bằng chứng số cho hai phần hiện mới chỉ có chứng minh, gồm Part II (hai tham số riêng α, β) và Part III (miền báo giá không đóng). Kết quả sẽ vào một section mới của Chapter 5 ("Experiments for Parts II and III") và thay câu trong Limitations: *"Parts II and III are theoretical..."*.

Nguyên tắc chung (giữ như Chapter 5):
- Dùng **đúng các input đã có** của bài báo: cùng seed, cùng 5 cell synthetic, cùng 30 input mỗi cell. Không sinh instance mới.
- Pool gốc là **R** (pool Pareto theo bundle do Algorithm A1.1 sinh ra), **không** phải K\*. Lý do: K\*² ⊇ K\*¹, nên có route nằm ngoài K\*¹ mà vẫn phải được giữ.
- Báo cáo mean ± SD (sample SD) qua 30 input. So sánh cặp bằng Wilcoxon signed-rank, chỉnh Holm trong từng bảng. Số chữ số có nghĩa giống Table 4 của bài báo.
- CPLEX 12.10, mỗi MIP 1 thread, gap 0. Phần cứng như Chapter 5.
- Mọi con số đưa vào thesis phải truy được về một bảng trong file này.

---

## 0. Tham số và nguồn

| Ký hiệu | Giá trị | Nguồn |
|---|---|---|
| A (cost per km α) | [0.38, 0.68] USD/km | AAA *Your Driving Costs* 2026: 61.73 cent/mile (small sedan) đến 109.66 cent/mile (half-ton pickup), chia 1.609344 |
| B (value of time β) | [18, 25] USD/h | Như Θ của Part I (Li & Zhang 2026) |
| κ (Part I) | 0.45 USD/km | IRS Notice 2026-10 |
| Type thật để sinh report | α ~ U[0.38, 0.68], β ~ U[18, 25], độc lập | Study design (giống θ ~ U[18,25] ở bài báo) |
| Các tham số còn lại | như Table `tab:exp-setup` | Bài báo |

Tỷ số dùng cho convex-hull prefilter (km/h): [β_min/α_max, β_max/α_min] = [18/0.68, 25/0.38] = **[26.47, 65.79]**. Part I tương ứng là [18/0.45, 25/0.45] = [40.00, 55.56].

**Atlanta không dùng cho Part II**, vì κ = 0 và không có time window. Mỗi bundle chỉ có một route không bị trội, nên L và W tỉ lệ với nhau và frontier 2D không có gì để đo. Hãy ghi rõ lý do này trong thesis.

---

## 1. Chuẩn bị (bắt buộc trước khi chạy chính)

### 1.1 Cặp (L, W) cho Part II
- Với synthetic: `L_r = K_r / κ`, κ = 0.45. Với OD đây là quãng đường **thêm** so với chuyến trực tiếp, đúng theo (eq. p2-L).
- Kiểm tra: R sinh với cặp (K, W) và R sinh với cặp (L, W) phải **giống hệt nhau** trên 5 input mỗi cell (Proposition `p:p2-dom`). Ghi số route và hash của hai pool.

### 1.2 Cài đặt phép thử frontier 2D (Algorithm A2)
Với mỗi route r cần ba cách tính, để kiểm chéo:
1. **LP**: `max t` với ràng buộc `t ≤ a(L_r' − L_r) + b(W_r' − W_r) + q(S_r \ S_r')` cho mọi r' ∈ D(r), α_min ≤ a ≤ α_max, β_min ≤ b ≤ β_max. Giải bằng HiGHS (`scipy.optimize.linprog`) hoặc CPLEX LP. Giữ r nếu `t* > ε_fr`.
2. **Vertex enumeration**: tính μ_r tại mọi điểm ứng viên của Lemma `l:planes`(iii), gồm 4 góc, giao của mỗi cặp mặt phẳng với 4 cạnh, và giao của mỗi bộ ba mặt phẳng nằm trong hình chữ nhật. Chỉ dùng trên cell (20,40) để kiểm chéo, vì độ phức tạp O(|D|³).
3. **Hull prefilter** (Proposition `p:p2-hull`): với mỗi bundle, tính bao lồi dưới của các cặp (L, W). Loại route không phải đỉnh của bao, và đỉnh mà khoảng tỷ số b/a của các đường tựa không giao [26.47, 65.79]. Prefilter chạy trước LP.

- Tolerance: `ε_fr` lấy **đúng bằng ngưỡng margin dương đang dùng cho frontier 1D** trong code hiện tại. Không tự chọn giá trị mới.
- Dùng bản in-loop (Proposition `p:inloop`) với D'(r): route của bundle nhỏ hơn chỉ lấy từ những route đã được chấp nhận.
- Với mỗi route giữ lại, lưu **certificate**: (a\*, b\*, t\*) và loại điểm tối ưu, gồm corner, edge (giao 2 mặt phẳng trên cạnh) hoặc interior (giao 3 mặt phẳng).

### 1.3 Unit test (phải pass hết)
| Test | Kỳ vọng |
|---|---|
| Example `ex:p2` (r_a..r_e, q = 13, 45) | LP(r_c) = 0.9335 tại (0.6051, 21.09), loại interior; LP(r_b) = 24.52; LP(r_d) = 2.94; LP(r_a) = −2.36; LP(r_e) = −0.764; r_e bị hull prefilter loại |
| Lát cắt a = 0.45 của Example `ex:p2` | max μ_{r_c} = 0 → r_c ∉ K\*¹ |
| Example `ex:twin` (1D) | Khớp kết quả của bài báo |
| Example `ex:p3-finite`, Θ = {18, 25} | K\* chặt rỗng; K^lex giữ đúng 1 route mỗi type; V tăng từ 22 lên 50 nếu dùng K\* chặt |
| Kiểm chéo LP và vertex enumeration | Cùng quyết định giữ/xóa cho mọi route của 30 input ở (20,40) |
| Kiểm tra certificate | Tính lại μ_r(a\*, b\*) bằng `fractions.Fraction` trên 200 route ngẫu nhiên ở (20,40): dấu khớp với quyết định |

---

## 2. Part II: thí nghiệm

### E1. Kích thước pool và chi phí của phép thử frontier
- Cell: 5 cell synthetic, a = 0.9, B = 3, 30 input. Thêm (40,40) với a = 0.5 và 0.7.
- Pool cần tính: R, K\*¹ = K\*({0.45} × B), K\*² = K\*(A × B).
- Đo cho mỗi input (cộng tất cả driver, tách theo GW/OD):
  - |R|, |K\*¹|, |K\*²|, |K\*² \ K\*¹|, |K\*¹ \ K\*²| (phải bằng 0).
  - Số route bị hull prefilter loại, và số LP thực sự phải giải.
  - Thời gian phép thử: (i) LP không prefilter, (ii) prefilter + LP. Cộng thêm (iii) vertex enumeration ở (20,40).
  - Tỷ lệ loại điểm tối ưu (corner / edge / interior) của các route thuộc K\*², và riêng của K\*² \ K\*¹.
- Giả thuyết theo lý thuyết: K\*¹ ⊆ K\*² trên **100%** input (Proposition `p:p2-slices`), và |K\*²| nằm giữa |K\*¹| và |R|.

**Bảng P2-1. Pool size by setting (B = 3), đơn vị nghìn route**

| (m,n) | a | \|R\| | \|K\*¹\| | \|K\*²\| | \|K\*² \ K\*¹\| | Hull-rejected (%) |
|---|---|---|---|---|---|---|

**Bảng P2-2. Cost of the two-dimensional test**

| (m,n) | LP solved (10³) | Time LP only (s) | Time hull + LP (s) | Corner / edge / interior (%) |
|---|---|---|---|---|

### E2. Kiểm tra tính an toàn và phản ví dụ của việc prune 1D
- Mục tiêu:
  - (a) Xác nhận Theorem `t:p2-frontier`(a) bằng số.
  - (b) Đo thiệt hại khi prune bằng K\*¹ (κ cố định) trong khi report là hai chiều. Đây là hệ quả của Proposition `p:p2-slices`.
- Report profile: với mỗi input, sinh **10 profile** (a_i, b_i) ~ U(A × B) cho tất cả driver, seed cố định theo (input, profile).
- Cell và pool tham chiếu:
  - (20,40) và (40,40): so K\*² với **R** (R làm chuẩn).
  - (40,80) và (80,80): so K\*¹ với **K\*²** (K\*² làm chuẩn, vì đã chứng minh an toàn và R quá đắt).
  - (80,160): không chạy, vì quá đắt.
- Với mỗi profile: giải WDP và mọi bài toán removal, rồi tính payment.
- Đo:
  - max |ΔV|, max |ΔV_{−k}|, max |Δp_i| giữa K\*² và R. Kỳ vọng ≤ 10⁻⁶ trên **mọi** profile.
  - Với K\*¹: số profile có V(K\*¹) > V(chuẩn) + 10⁻⁶, mức tăng chi phí trung bình (%) trên các profile đó, và số profile có ít nhất một payment khác.
  - Số profile mà allocation tối ưu dùng ít nhất một route thuộc K\*² \ K\*¹.

**Bảng P2-3. Safety audit with two-dimensional reports**

| (m,n) | Profiles | Max \|ΔV\| (K\*² vs ref) | Max \|Δp\| | Profiles with V(K\*¹) > V | Mean cost increase (%) | Profiles using K\*² \ K\*¹ |
|---|---|---|---|---|---|---|

### E3. Thời gian sau bidding
- Cùng profile và cell như E2, thêm (80,80) cho K\*¹ và K\*².
- Đo post-bid time (WDP + toàn bộ removal) trên R, K\*¹ (chỉ để tham khảo vì không an toàn) và K\*².
- Báo cáo tỷ số cặp R/K\*² và K\*²/K\*¹ (mean ± SD theo input).

**Bảng P2-4. Post-bid time (s), two-dimensional reports**

| (m,n) | R | K\*¹ | K\*² | R/K\*² | K\*²/K\*¹ |
|---|---|---|---|---|---|

### E4. Hệ quả kinh tế khi chi phí theo km là thông tin riêng
- Cell (40,40), a ∈ {0.5, 0.7, 0.9}, 30 input, report trung thực với type thật sinh như mục 0, pool K\*².
- Đo:
  - Tổng chi phí thật tối ưu.
  - Payment overhead = (tổng payment + giá FD − chi phí tối ưu) / chi phí tối ưu, để so với mức 25.4% của Part I ở a = 0.9.
  - Tỷ lệ đơn do GW / OD / FD phục vụ.

**Bảng P2-5. Allocation and payments with two-dimensional types, (40,40)**

| a | Optimal cost (USD) | Payment overhead (%) | GW / OD / FD share (%) |
|---|---|---|---|

---

## 3. Part III: thí nghiệm

Miền mở và miền nửa mở **không cần thí nghiệm**. Proposition `p:p3-closure` cho thấy pool trùng với pool của miền đóng, và code chỉ đánh giá tại các điểm đầu mút như cũ. Ghi một câu như vậy trong thesis là đủ.

### E5. Bỏ cận trên của báo giá
- Cell (40,40) và (80,80), a = 0.9, B = 3, 30 input, Part I (κ = 0.45).
- Miền Θ = [18, θ̄] với θ̄ ∈ {25, 30, 40, 60, ∞}. Với θ̄ = ∞ dùng Proposition `p:p3-unbounded`(iv): bỏ điểm đầu mút trên khỏi tập ứng viên.
- Đo:
  - |K\*(Θ)| và post-bid time tại report θ_i ~ U[18,25] (cùng profile cho mọi θ̄).
  - θ̂_i của từng driver (breakpoint lớn nhất của các envelope). Báo cáo median [Q1, Q3] và tỷ lệ driver có θ̂_i ≤ 25.
  - Ngưỡng thua FD của từng driver, max_r (q(S_r) − K_r)/W_r theo Proposition `p:p3-unbounded`(v). Báo cáo median [Q1, Q3].
- Giả thuyết: |K\*| tăng theo θ̄ rồi **bão hòa**, và giá trị tại ∞ bằng giá trị tại max θ̂_i.

**Bảng P3-1. Frontier size when the report cap is raised**

| (m,n) | θ̄ = 25 | 30 | 40 | 60 | ∞ | θ̂_i median [Q1, Q3] |
|---|---|---|---|---|---|---|

### E6. Menu type hữu hạn
- Cell (40,40), a = 0.9, 30 input.
- Hai menu:
  - Part I: Θ₃ = {18, 21.5, 25} và Θ₅ = {18, 19.75, 21.5, 23.25, 25}.
  - Part II: Θ₃ × {0.38, 0.53, 0.68} (9 type).
- Thứ tự cố định ω cho K^lex là thứ tự output của Algorithm A1.1.
- Đo:
  - |K\*(Θ_fin)| (frontier chặt), |K^lex(Θ_fin)| và |K\*(conv Θ_fin)| (miền liên tục tương ứng).
  - Kiểm tra cận Theorem `t:p3-lex`(c): max số route mỗi bundle trong K^lex ≤ |Θ_fin| trên mọi driver.
  - Số bundle có ít nhất hai route **tie** tại một type trong menu (tolerance 10⁻⁹). Đây là trường hợp duy nhất làm K\* chặt mất an toàn.
  - An toàn: 10 profile mỗi input với report rút từ menu. So V và V_{−k} của K^lex và của K\* chặt với R. Kỳ vọng K^lex luôn khớp; K\* chặt chỉ lệch khi có tie.

**Bảng P3-2. Finite type menus, (40,40)**

| Menu | \|Θ\| | \|K\* chặt\| | \|K^lex\| | \|K\*(conv Θ)\| | Max routes/bundle in K^lex | Bundles with ties | Profiles with V(K\* chặt) > V(R) |
|---|---|---|---|---|---|---|---|

---

## 4. Ngân sách thời gian (ước tính từ Table 4 của bài báo)

| Khối | Ước tính | Ghi chú |
|---|---|---|
| E1 | vài giờ | Không cần giải MIP; ~1.0M LP ở (80,160), chạy song song theo input |
| E2–E3 với R ở (40,40) | ~60 s × 10 profile × 30 input ≈ 5 giờ (1 thread) | R post-bid 60.40 s ở Table 4 |
| E2–E3 ở (40,80), (80,80) | phụ thuộc \|K\*²\| | Nếu một profile vượt 3,600 s thì giảm còn 5 profile, và ghi rõ số profile thật trong bảng |
| E4–E6 | < 1 ngày | Chỉ dùng pool đã prune |

Chạy song song các job single-thread như ở Chapter 5. Chỉ so thời gian giữa các pool **chạy cùng batch**.

---

## 5. Output cần trả về

- Folder `results/part2_part3/`:
  - `E1_pools.csv`: mỗi dòng là một driver, gồm input id, cell, class, |R|, |K\*¹|, |K\*²|, số route bị hull loại, số LP, thời gian, và số corner/edge/interior.
  - `E2_E3_profiles.csv`: mỗi dòng là một (input, profile, pool), gồm V, các V_{−k}, payment, post-bid time và status của solver.
  - `E5_cap.csv`, `E6_menus.csv`.
  - `certificates_K2.parquet`: route id, a\*, b\*, t\* và loại điểm tối ưu.
- `tables.tex`: Bảng P2-1 đến P3-2 ở dạng LaTeX, cùng style với `tab:performance` (mean ± SD, ký hiệu `\kern.45pt\(\pm\)\kern.45pt`).
- `AUDIT.md`: kết quả unit test ở mục 1.3, max sai lệch ở E2, danh sách mọi profile bị timeout hoặc lỗi solver, và hash của pool R dùng cho từng input.

## 6. Cách đưa vào thesis (sau khi có số)

- Thêm `\section{Experiments for Parts II and III}` vào cuối Chapter 5, trước Discussion, với Bảng P2-1, P2-3, P2-4, P3-1, P3-2. Hai bảng P2-2 và P2-5 cho vào Appendix A.
- Sửa đoạn "Implications of Parts II and III" trong Discussion và câu tương ứng trong Limitations (Chapter 6) theo kết quả thật.
- Không viết con số nào chưa có trong `tables.tex`.