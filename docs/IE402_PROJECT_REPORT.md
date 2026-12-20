# Ứng dụng GIS 3D trong đánh giá nguy cơ sạt lở đất và cảnh báo thiên tai tại Trà Leng

**IE402 – Hệ thống Thông tin Địa lý 3 chiều** · Trường Đại học Công nghệ Thông tin, ĐHQG TP.HCM  
**Mô hình & kỹ thuật GIS 3D:** Mô hình `DEM/TIN 2.5D`, `B-Rep/UDM LOD1` (`PolyhedralSurfaceZ`), Chồng lớp Raster đa tiêu chí (`Map Algebra` – AHP), Vùng đệm (`Buffer` trên `EPSG:32648`), Bài toán chiều thời gian (`Snapshot` – Ch6), CSDL không gian `PostGIS` (`GiST R-Tree`, `OGC ST_*` – Ch7), WebGIS 3D (`CesiumJS`) & `QGIS 3D`.

## 1. Khu vực và câu hỏi nghiên cứu

Nhóm chọn khu vực Trà Leng, Nam Trà My, Quảng Nam theo địa danh tại thời điểm bão Molave tháng 10/2020. Khi xem bản đồ trong đợt bão, nhóm thấy vùng nguy cơ cao phủ gần hết khung nghiên cứu. Vì vậy, ngoài việc đếm số vết sạt lở nằm trong vùng này, nhóm tính cả diện tích phải khoanh để bao phủ các vết đó.

Khung DEM có 382 cột và 375 hàng, mỗi ô rộng 30 × 30 m. Tổng diện tích phẳng là **128,925 km²** theo hệ tọa độ WGS 84 / UTM 48N (EPSG:32648). Các số liệu dưới đây tính theo khung chữ nhật của DEM, không đại diện cho toàn bộ huyện.

| Thành viên | Công việc | Sản phẩm dùng chung |
|---|---|---|
| [Người 1](../nguoi_1_dia_hinh_3d/README.md) | Xử lý địa hình, dựng TIN, gán cao độ cho công trình và đường, vẽ mặt cắt | DEM, điểm độ dốc, hạ tầng, dự án QGIS |
| [Người 2](../nguoi_2_dia_chat_mo_hinh/README.md) | Mô phỏng thạch học, lập bảng điểm và chồng lớp | Raster điểm đá, mô hình QGIS, ba bản đồ LSI |
| [Người 3](../nguoi_3_mua_sat_lo/BAO_CAO.md) | Tổng hợp mưa, xử lý kiểm kê sạt lở, kiểm chứng theo điểm và diện tích | Mưa hai kỳ, 115 đa giác và điểm đại diện, kết quả ROC-AUC |

## 2. Quy trình phân tích không gian 6 bước (IE402 – Chương 8)

### Bước 1. Xác định vấn đề & Chọn hai kỳ `Snapshot` (IE402 Ch6)

Nhóm dùng cùng địa hình, thạch học và trọng số cho hai khoảng ba ngày. Kỳ 22–24/10 có ít mưa. Kỳ 26–28/10 bao gồm ngày xảy ra sạt lở ở Trà Leng. Nhóm cũng chạy một raster mưa mẫu do người 2 tạo để thử mô hình. Kịch bản mẫu không gắn với một đợt mưa quan trắc.

### Bước 2. Chuẩn bị và kiểm tra dữ liệu (`DEM/TIN 2.5D`, `B-Rep/UDM LOD1`, `LineStringZ`)

**Địa hình.** DEM Copernicus GLO-30 có cao độ từ 162,3 đến 1.712 m, trung bình 715 m. Độ dốc trung bình là 23,9°, lớn nhất 61,5°. Nhóm dựng TIN Delaunay từ 1.791 đỉnh, tạo 3.471 tam giác. Mỗi vị trí có một cao độ nên DEM và TIN biểu diễn địa hình 2,5D. Công trình được dựng thành khối `B-Rep/UDM LOD1` (`PolyhedralSurfaceZ` trong PostGIS) từ mặt bằng và chiều cao; mạng lưới đường giao thông biểu diễn dưới dạng `LineStringZ`.

Trong dữ liệu Overture của nhóm có 1.200 công trình, 78 đối tượng đường và 102 đối tượng thủy văn. Một số tuyến đi ra rồi quay lại khung DEM. Sau khi cắt theo khung và tách các phần rời nhau, nhóm thu được **79 đoạn đường và 106 đoạn thủy văn**. Tại mỗi vị trí, nhóm lấy giá trị của ô chứa điểm. Tuyến mặt cắt A–B dài 2.315,7 m, gồm 80 mẫu, cao độ từ 706,4 đến 923,0 m.

![Mặt cắt địa hình và độ dốc A–B](../nguoi_1_dia_hinh_3d/outputs/tra_leng_cross_section.png)

*Hình 1. Cao độ và độ dốc trên cùng tuyến qua khu vực Thôn 1.*

**Thạch học.** Nhóm chưa có ranh giới địa chất khảo sát đủ chi tiết. [Mã của người 2](../nguoi_2_dia_chat_mo_hinh/run.py) làm trơn DEM, lấy các phân vị 22 và 78 của cao độ, sau đó xét thêm ngưỡng dốc 27°. Bốn mã Q_al, PR_kd, PZ_bg và FZ_tm nhận lần lượt 2, 3, 4 và 5 điểm. Đây là các lớp mô phỏng. Độ sét 38,1% trong tệp tham chiếu không tham gia công thức LSI. Việc dùng độ dốc để tạo lớp đá có thể làm tăng ảnh hưởng của địa hình trong mô hình.

**Mưa và kiểm kê.** Chín vị trí truy vấn Open-Meteo trả về sáu ô nguồn khác nhau. Nhóm nội suy IDW và hiệu chỉnh theo cao độ như mô tả trong [báo cáo mưa](../nguoi_3_mua_sat_lo/BAO_CAO.md). Tổng mưa 26–28/10 ở giữa khung là 289,0 mm, trung bình trên raster là 277,6 mm. Độ phân giải ô hiển thị 30 m không thể hiện mật độ đo mưa.

Trong [phụ lục S1 của Das và cộng sự](https://doi.org/10.1371/journal.pone.0308494.s002), có 121 bản ghi trong khung. Nhóm giữ 115 đa giác có mã Landslide bằng 1, sửa 6 hình học chưa hợp lệ, lấy một điểm bên trong mỗi đa giác và gán cao độ từ DEM. Các điểm chỉ xác định đến tháng 10/2020.

### Bước 3. Chọn phương pháp, Chấm điểm & Chồng lớp Raster (`Map Algebra` – trọng số AHP)

Độ dốc và lượng mưa bắt đầu ở mức 1. Mỗi lần vượt một mốc, điểm tăng thêm một bậc. Các mốc độ dốc là 10°, 20°, 30°, 40°. Các mốc mưa là 25, 75, 150, 250 mm trong ba ngày. Nhóm áp dụng phép chồng lớp Raster (`Map Algebra`) với bộ trọng số mặc định trong [bảng AHP](../nguoi_2_dia_chat_mo_hinh/inputs/ahp_weights.csv).

**LSI = 0,40 × điểm độ dốc + 0,30 × điểm thạch học + 0,30 × điểm mưa.**

Ma trận so sánh được dựng từ tỷ số giữa các trọng số nên `CR = 0.000` (`< 0.10`). Kết quả này phản ánh cách dựng ma trận. Để xem mô hình có phân biệt được các vị trí sạt lở hay không, nhóm kiểm chứng riêng ở bước 5.

### Bước 4. Thực hiện phân tích — So sánh 2 kỳ `Snapshot` & Vùng đệm (`Buffer` trên `EPSG:32648`)

![So sánh phân vùng hai kỳ mưa](../nguoi_2_dia_chat_mo_hinh/outputs/lsi_so_sanh_2_ky_map.png)

*Hình 2. Hai bản đồ dùng chung ngưỡng LSI. Diện tích được tính bằng số ô nhân với 0,0009 km².*

| Chỉ tiêu | Ít mưa | Mưa mẫu | Molave |
|---|---:|---:|---:|
| Mưa ba ngày trung bình (mm) | 0,6 | 162,1 | 277,6 |
| LSI trung bình | 2,587 | 3,368 | 3,785 |
| Thấp, LSI < 2,2 (km²) | 33,921 | 3,523 | 0,000 |
| Trung bình, 2,2 ≤ LSI < 3 (km²) | 53,945 | 33,064 | 13,705 |
| Cao, 3 ≤ LSI < 3,8 (km²) | 37,148 | 54,805 | 52,395 |
| Rất cao, LSI ≥ 3,8 (km²) | 3,911 | 37,533 | 62,825 |
| **Cao và rất cao (km²)** | **41,059** | **92,337** | **115,220** |
| Công trình đạt tiêu chí trong 1.200 công trình | 9 | 289 | 709 |
| Chiều dài các đoạn đường có LSI tại trọng tâm ≥ 3 (km) | 8,16 | 25,46 | 28,06 |
| Cấp mô phỏng trên WebGIS | 1 | 3 | 4 |

Nhóm cộng diện tích trước khi làm tròn nên tổng có thể lệch 0,001 km² so với phép cộng các dòng đã làm tròn. Mưa mẫu được quy đổi theo quy ước 45 mm cho mỗi điểm mưa.

Một công trình được tính khi mặt bằng giao vùng đệm và LSI tại trọng tâm từ 2,8 trở lên. Khi thanh điều chỉnh ở 150 m, vùng đệm sông suối là 150 m và vùng đệm đường là 90 m. Với đường, nhóm tính cả chiều dài mỗi đoạn đủ điều kiện tại trọng tâm. Đây là ước lượng theo đoạn, chưa đo phần đường giao từng ô nguy cơ.

### Bước 5. Đánh giá & Kiểm chứng ROC-AUC với 115 vết sạt lở Molave

![Các điểm, đa giác và kết quả kiểm chứng](../nguoi_3_mua_sat_lo/outputs/kiem_chung_molave_vs_it_mua.png)

*Hình 3. Cùng một tập vết Molave được đối chiếu với hai kịch bản mưa.*

| Chỉ tiêu | 22–24/10 | 26–28/10 |
|---|---:|---:|
| Diện tích khung có LSI ≥ 3 | 31,85% | 89,37% |
| Điểm đại diện có LSI ≥ 3 | 46/115 (40,00%) | 109/115 (94,78%) |
| Diện tích vết nằm trong vùng LSI ≥ 3 | 46,61% | 96,84% |
| ROC-AUC | 0,5628 | 0,5630 |

Nhóm so sánh 115 điểm đại diện với 142.740 ô nền nằm ngoài các bản ghi kiểm kê. Các cặp bằng điểm được tính 0,5. Ô nền vẫn có thể chứa vết chưa được ghi nhận. Khi tính theo diện tích, nhóm lấy phần giao của từng ô với hợp các đa giác để tránh đếm trùng.

Trong kỳ Molave, 142.366 trên 143.250 ô nhận 5 điểm mưa. So với kỳ ít mưa, LSI của các ô này cùng tăng 1,2 điểm. Nhiều ô vượt ngưỡng 3 nhưng thứ tự xếp hạng giữa các ô thay đổi rất ít. Vì vậy, dù 109 điểm nằm trong vùng cao hoặc rất cao, AUC chỉ tăng 0,0002 và **chưa đạt mục tiêu 0,70**. Tỷ lệ 94,78% không phải độ chính xác dự báo.

### Bước 6. Trình bày kết quả trên WebGIS 3D (`CesiumJS`), `QGIS 3D` & CSDL không gian `PostGIS` (IE402 Ch7)

Có thể thử vết 3632 tại 108,017526°Đ, 15,257324°B. LSI tăng từ 2,7 lên 3,9 khi chuyển từ kỳ ít mưa sang Molave. Vết 5310 trong kỳ ít mưa đạt đúng 3,8 nên thuộc cấp rất cao. Nhóm đối chiếu 230 lượt tra cứu trên hai kỳ với [bảng từng vết](../nguoi_3_mua_sat_lo/outputs/doi_chieu_tung_vet.csv) và các raster. Cả 230 lượt khớp về cao độ, độ dốc, LSI và cấp nguy cơ.

WebGIS 3D (`CesiumJS`) đọc GeoTIFF và GeoPackage qua FastAPI; song song, các dự án `QGIS 3D` cho phép từng thành viên mở và kiểm tra trực tiếp. Phần [PostGIS](IE402_DATABASE_DESIGN.md) hiện thực kiến trúc dữ liệu IE402 Chương 7 với chỉ mục không gian `GiST R-Tree` và các hàm **OGC `ST_*`** (`ST_DWithin`, `ST_Intersects`, `ST_3DIntersects`, `ST_Volume`, `ST_Within`). Với vùng đệm `Buffer` mặc định trên hệ tọa độ phẳng `EPSG:32648` và điều kiện giao tam giác dốc từ 20°, truy vấn SQL đầu tiên trả 150 công trình. Tiêu chí này khác với ngưỡng LSI của bảng ở bước 4.

## 3. Kết luận

Trong khung nghiên cứu, diện tích từ cấp cao trở lên tăng khoảng 2,81 lần giữa hai kỳ. Kết quả giúp quan sát tác động của lượng mưa trong mô hình nhưng còn khoanh vùng quá rộng. Mưa tích lũy đến hết 28/10 có thể bao gồm cả thời gian sau sự kiện. Nhóm sử dụng bản đồ để phân tích hồi cứu. Để đánh giá khả năng cảnh báo sớm cần bổ sung bản đồ địa chất khảo sát, dữ liệu mưa trước thời điểm trượt và một tập sự kiện độc lập.
