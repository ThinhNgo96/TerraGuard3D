# Bảng Giải thích Điểm số và Trọng số Mô hình MCDA 3 Lớp (Người 2)

Nhóm mô phỏng ranh giới thạch học từ DEM và độ dốc. Các tên nhóm đá và điểm số là giả định của đồ án, chưa được kiểm chứng bằng bản đồ địa chất khảo sát.

**Công thức chồng lớp (Map Algebra – IE402 Ch8):**
$$LSI = 0.40 \times \text{Điểm Độ dốc} + 0.30 \times \text{Điểm Đá (Lithology)} + 0.30 \times \text{Điểm Mưa 3 ngày}$$

- **Chỉ số nhất quán AHP (Saaty CR):** `0.0000` (`< 0.10` — đạt chuẩn nhất quán)
- **Tham chiếu độ sét SoilGrids:** `38.1%` (ISRIC SoilGrids 2.0 (Regional Survey Baseline))

## 1. Trọng số 3 lớp nhân tố (đọc từ `inputs/ahp_weights.csv`)
| Lớp dữ liệu | Trọng số AHP | Vai trò vật lý |
|---|---|---|
| **Độ dốc địa hình (DEM Slope)** | **40%** | Quyết định thành phần lực cắt trọng trường trên mái dốc |
| **Địa chất / Nhóm đá (Lithology)** | **30%** | Phản ánh độ bền cơ lý, mức độ phong hóa và nứt nẻ |
| **Lượng mưa tích lũy 3 ngày** | **30%** | Tác nhân kích hoạt bão hòa nước lỗ rỗng và trượt nông |

## 2. Bảng chấm điểm Nhóm đá / Thạch học (đọc từ `inputs/lithology_rules.csv`)
| Mã thành tạo | Nhóm đá (Lithology) | Điểm | Giải thích |
|---|---|---|---|
| `Q_al` | Trầm tích sườn tích – aluvi thung lũng Sông Leng | **2** | Đất cát pha – cuội sỏi thung lũng độ dốc thấp, ít bị cắt mái tự nhiên |
| `PR_kd` | Đá phiến kết tinh hệ tầng Khâm Đức (nứt nẻ trung bình) | **3** | Đá phiến mica, gneiss bị phong hóa vỏ trung bình dọc sườn cao |
| `PZ_bg` | Granitoid phức hệ Bến Giằng – Quế Sơn phong hóa sâu | **4** | Vỏ phong hóa dày giàu sét (SoilGrids), dễ bão hòa và trượt nông khi mưa lớn |
| `FZ_tm` | Đới dập vỡ kiến tạo – đứt gãy Trà My – Trà Leng | **5** | Đất đá dập vỡ mạnh, liên kết yếu, tập trung dọc đới đứt gãy và sườn dốc đứng |

## 3. Phân cấp Chỉ số Nguy cơ Sạt lở (LSI)
| Cấp nguy cơ | Ngưỡng LSI | Ý nghĩa cảnh báo |
|---|---|---|
| **Thấp** | `< 2.2` | Sườn ổn định tương đối |
| **Trung bình** | `2.2 – 3.0` | Theo dõi khi mưa kéo dài |
| **Cao** | `3.0 – 3.8` | Nguy cơ sạt lở cao, cảnh báo dân cư |
| **Rất cao** | `≥ 3.8` | Nhóm có điểm LSI cao nhất trong mô hình |
