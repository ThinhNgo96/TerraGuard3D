"""
Master Pipeline Runner — Chạy tuần tự 3 phần việc của nhóm (Trà Leng, Nam Trà My):
  1. Người 1: Địa hình 3D (DEM, Độ dốc 1-5, TIN, Hạ tầng 3D, Mặt cắt Trà Leng, QGIS 3D)
  2. Người 3: Mưa tháng 10/2020 (Molave 26-28/10 vs Ít mưa 22-24/10) & Vết sạt lở Molave
  3. Người 2: Địa chất (Lithology 1-5), Chạy thử mưa mẫu, Chồng 3 lớp AHP & QGIS .model3
  4. Người 3 (Validation): Kiểm chứng định lượng ROC-AUC & dịch chuyển nguy cơ (Molave vs Ít mưa)
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT_DIR))

from nguoi_1_dia_hinh_3d.run import main as run_nguoi_1  # noqa: E402
from nguoi_2_dia_chat_mo_hinh.run import main as run_nguoi_2  # noqa: E402
from nguoi_3_mua_sat_lo.run import main as run_nguoi_3, run_validation_if_ready  # noqa: E402


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--require-auc", action="store_true", help="Trả mã lỗi nếu AUC Molave dưới 0,70")
    args = parser.parse_args()
    print("=== BƯỚC 1/4: NGƯỜI 1 – ĐỊA HÌNH 3D (TRÀ LENG) ===")
    run_nguoi_1()

    print("\n=== BƯỚC 2/4: NGƯỜI 3 – MƯA 10/2020 & VẾT SẠT LỞ BÃO MOLAVE ===")
    run_nguoi_3()

    print("\n=== BƯỚC 3/4: NGƯỜI 2 – ĐỊA CHẤT & MÔ HÌNH CHỒNG 3 LỚP MCDA ===")
    run_nguoi_2()

    print("\n=== BƯỚC 4/4: KIỂM CHỨNG ĐỊNH LƯỢNG (BÃO MOLAVE VS KỲ ÍT MƯA) ===")
    val = run_validation_if_ready()
    if val:
        m = val["molave_2020_10_26_28"]
        d = val["dry_2020_10_22_24"]
        print(f"  Kỳ ít mưa (22–24/10): High+VHigh={d['high_risk_area_km2']} km² | Detection={d['detection_rate_pct']}% | AUC={d['auc']}")
        print(f"  Bão Molave (26–28/10): High+VHigh={m['high_risk_area_km2']} km² | Detection={m['detection_rate_pct']}% | AUC={m['auc']}")
        if m["auc"] < 0.70:
            message = f"AUC Molave {m['auc']:.4f} chưa đạt mục tiêu 0,70. Chỉ dùng để phân tích hồi cứu."
            if args.require_auc:
                raise SystemExit(message)
            print(message)
    print("\n=== HOÀN TẤT TOÀN BỘ PIPELINE 3 NGƯỜI ===")
