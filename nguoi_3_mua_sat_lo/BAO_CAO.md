# Mưa tháng 10/2020 và các vết sạt lở ở Trà Leng

Khi đặt hai bản đồ cạnh nhau, nhóm thấy phần lớn khung Trà Leng chuyển sang màu cam và đỏ trong đợt bão Molave. Câu hỏi đặt ra là bản đồ có khoanh được các sườn dốc đã xảy ra sạt lở hay chỉ đơn giản là xếp gần như cả khu vực vào nhóm nguy cơ cao. Để kiểm tra, nhóm so sánh diện tích được xếp loại cao và rất cao với diện tích vết trượt thực tế nằm trong hai cấp này.

## 1. Chọn hai khoảng thời gian

Nhóm chọn khoảng 26–28/10/2020 vì ngày 28/10 có vụ sạt lở tại Trà Leng. Kỳ đối chiếu là 22–24/10, cùng tháng, cũng dài ba ngày và có lượng mưa thấp. Cả hai bản đồ dùng chung địa hình, lớp điểm địa chất và trọng số. [Ghi nhận sự kiện tại Trà Leng, Báo Chính phủ](https://baochinhphu.vn/moi-bien-phap-tim-kiem-nguoi-mat-tich-o-tra-leng-102281631.htm)

Tại vị trí truy vấn giữa khung, ngày 26/10 có 2,9 mm, ngày 27/10 có 15,1 mm và ngày 28/10 có 271,0 mm. Riêng ngày 28 chiếm gần 94% tổng mưa ba ngày. Ngày mưa lớn nhất tháng lại là 11/10 với 286,8 mm. Nhóm chọn đợt cuối tháng vì có bộ vết trượt được lập riêng cho bão Molave.

![Mưa ngày theo dữ liệu do nhóm lưu](outputs/bieu_do_mua_thang10_2020.png)

*Hình 1. Cột thể hiện mưa ở vị trí truy vấn giữa khung. Đường nối các giá trị trung bình của sáu ô nguồn khác nhau.*

## 2. Tạo lớp mưa cho mô hình

Khung DEM của nhóm rộng 382 ô và cao 375 ô. Mỗi ô có cạnh 30 m, tương ứng tổng diện tích phẳng **128,925 km²**. Phạm vi thống kê là hình chữ nhật theo DEM quanh Trà Leng, nhỏ hơn phạm vi toàn huyện Nam Trà My. Nhóm dùng hệ tọa độ EPSG:32648 để ghép đúng với lớp độ dốc và thạch học.

Tệp Open-Meteo có chín vị trí truy vấn theo lưới 3 × 3. Khi kiểm tra tọa độ trả về, nhóm thấy chỉ có sáu ô khác nhau. Vì vậy, nhóm tính thêm trung bình trên sáu ô sau khi loại trùng để xem tổng mưa chênh lệch bao nhiêu so với kết quả nội suy.

| Cách tính tổng mưa ba ngày | 22–24/10 | 26–28/10 |
|---|---:|---:|
| Vị trí truy vấn giữa khung | 0,6 mm | 289,0 mm |
| Trung bình sáu ô nguồn | 0,62 mm | 280,08 mm |
| Trung bình raster dùng trong mô hình | 0,6 mm | 277,6 mm |

Để ghép với phần của hai bạn, nhóm giữ cách nội suy theo nghịch đảo bình phương khoảng cách (IDW) tại chín vị trí truy vấn. Với khoảng cách d tính bằng mét, trọng số trước khi chuẩn hóa là 1/(d² + 100). Sau đó, hệ số điều chỉnh theo cao độ trong mã nguồn nhóm thay đổi từ 0,94 đến 1,08. Đây là giả định của mô hình. Những chi tiết theo sườn núi trên bản đồ mưa có một phần do hệ số này tạo ra. Dữ liệu mưa gốc có độ phân giải thô hơn lưới hiển thị 30 m.

![Hai bản đồ cùng thang màu lượng mưa](outputs/ban_do_mua.png)

*Hình 2. Tổng mưa trên cùng thang màu. Nền đổ bóng giúp nhận ra sườn và thung lũng.*

Hai kỳ dùng chung các mốc 25, 75, 150 và 250 mm/3 ngày. Điểm bắt đầu từ 1, tăng một bậc mỗi khi lượng mưa vượt qua một mốc. Chẳng hạn đúng 250 mm vẫn được 4 điểm. Đây là quy ước tính điểm của đồ án.

## 3. Đối chiếu với vết trượt Molave

Nhóm dùng lớp Molave_landslides trong phụ lục S1 của Das và cộng sự. Trong khung DEM có 121 bản ghi. Nhóm giữ **115 đa giác có trường Landslide bằng 1**, để riêng sáu bản ghi có mã 0 và sửa sáu hình học chưa hợp lệ trong tập được giữ. Mỗi vết có một mã theo thứ tự bản ghi gốc để tra lại. [Dữ liệu kiểm kê S1](https://doi.org/10.1371/journal.pone.0308494.s002)

Diện tích trung vị một vết chỉ khoảng 263 m², trong khi một ô raster rộng 900 m². Nếu chỉ đếm ô có tâm nằm trong vết thì dễ bỏ sót các vết nhỏ. Nhóm lấy giao giữa đa giác và từng ô 30 m để cộng đúng phần diện tích nằm trong mỗi cấp. Khi hiển thị trên Cesium, mỗi đa giác được biểu diễn thêm bằng một điểm nằm bên trong vết, có cao độ lấy từ DEM.

![Các vết kiểm kê trên bản đồ hai kỳ](outputs/kiem_chung_molave_vs_it_mua.png)

*Hình 3. Cả hai hình dùng cùng bộ vết của bão Molave. Hình bên trái cho biết các vị trí này được xếp vào cấp nào nếu thay lượng mưa bằng kỳ 22–24/10.*

| Chỉ tiêu | 22–24/10 | 26–28/10 |
|---|---:|---:|
| Diện tích có chỉ số LSI từ 3 trở lên | 41,06 km² | 115,22 km² |
| Tỷ lệ trên toàn khung | 31,85% | 89,37% |
| Diện tích vết nằm trong vùng LSI ≥ 3 | 40.426 m² | 83.989 m² |
| Tỷ lệ trên tổng diện tích vết (86.728 m²) | 46,61% | 96,84% |
| Số điểm đại diện có LSI ≥ 3 | 46/115 | 109/115 |
| AUC khi so điểm đại diện với các ô nền | 0,5628 | 0,5630 |

Trong đợt bão, vùng cao và rất cao phủ **96,84% diện tích vết**, đồng thời chiếm **89,37% diện tích khung**. Chênh lệch giữa hai tỷ lệ chỉ là 7,47 điểm phần trăm. Nếu cần chọn một vài sườn dốc để ưu tiên kiểm tra thì bản đồ này còn khoanh vùng khá rộng.

Nhóm tính AUC bằng cách so sánh điểm LSI ngay tại 115 điểm đại diện với 142.740 ô nền nằm ngoài các đối tượng kiểm kê. Nếu hai bên bằng điểm, mỗi cặp được tính 0,5. Ô nền vẫn có thể có những vết chưa được ghi nhận. AUC ở đây đo khả năng xếp hạng vị trí có vết so với nền trong cùng khung.

## 4. Vì sao diện tích nguy cơ cao tăng mạnh nhưng AUC gần như giữ nguyên?

Trong kỳ ít mưa, toàn bộ 143.250 ô có điểm mưa bằng 1. Trong kỳ Molave, 142.366 ô được 5 điểm và 884 ô được 4 điểm. Vì trọng số mưa là 0,30 nên gần như toàn bản đồ được cộng cùng một lượng **0,30 × (5 − 1) = 1,20 điểm**. Nhiều ô cùng vượt ngưỡng 3, nhưng thứ tự cao thấp giữa các ô hầu như giữ nguyên.

Có thể kiểm tra trực tiếp với vết số 5378, vết lớn nhất trong tập đã lọc. Điểm đại diện nằm tại 108,056479°Đ và 15,173867°B, cao khoảng 1.102 m, độ dốc 30,1°. Ở ô này, điểm dốc là 4, điểm đá mô phỏng là 5.

| Kỳ mưa | Mưa tại ô đại diện | Phép tính LSI | Phân cấp |
|---|---:|---|---|
| 22–24/10 | 0,75 mm | 0,4 × 4 + 0,3 × 5 + 0,3 × 1 = 3,4 | Cao |
| 26–28/10 | 282,95 mm | 0,4 × 4 + 0,3 × 5 + 0,3 × 5 = 4,6 | Rất cao |

![Một vết sạt lở cắt qua nhiều ô raster](outputs/chi_tiet_vet.png)

*Hình 4. Chấm trắng là điểm đại diện dùng cho WebGIS. Đường viền là phần dùng để tính diện tích. Một vết có thể trải qua nhiều cấp nguy cơ.*

## 5. Phạm vi sử dụng kết quả

Kết quả minh họa cách mức nguy cơ thay đổi khi đưa mưa của hai thời kỳ vào cùng mô hình địa hình 3D. Tổng mưa tính đến hết 28/10 bao gồm cả lượng mưa sau thời điểm xảy ra sạt lở trong ngày, nên nhóm chỉ dùng kết quả để phân tích lại sự kiện. Lớp thạch học của người 2 cũng đang được mô phỏng từ địa hình và độ dốc. Muốn đánh giá khả năng cảnh báo trước, cần dữ liệu mưa trước thời điểm xảy ra sự kiện, lớp địa chất khảo sát và các đợt sạt lở khác để thử lại.

## Nguồn sử dụng

- [TerraGuard3D, dữ liệu địa hình và chuỗi Open-Meteo của nhóm](https://github.com/ThinhNgo96/TerraGuard3D/tree/5a8c6c2e1a9af0362da51556447d6dd3c99a67b7). Mưa ngày theo giờ Việt Nam, từ 01 đến 31/10/2020.
- [TerraGuard3D người 2, mô hình và hai bản đồ LSI](https://github.com/Shy-24730063/TerraGuard3D-Nguoi2/tree/57140f2a890fe9b5853d6804f94cb200d5657e67/dia_chat_mo_hinh). Trọng số độ dốc, địa chất, mưa lần lượt là 0,40, 0,30 và 0,30.
- [Das và cộng sự (2024), PLOS ONE](https://doi.org/10.1371/journal.pone.0308494). Dữ liệu kiểm kê Molave từ S1, được cắt, sửa hình học và tạo điểm đại diện cho đồ án. [Bản lưu Zenodo, CC BY 4.0](https://doi.org/10.5281/zenodo.11095611).
