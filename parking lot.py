import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, timedelta
import math


# ==========================================
# 核心資料結構與商業邏輯 (Backend / Model)
# ==========================================
class ParkingLotSystem:
    def __init__(self, capacity=10, hourly_rate=40):
        self.capacity = capacity
        self.hourly_rate = hourly_rate
        # 核心資料結構 1：Hash Table (dict)，以「車牌」為 Key，達到 O(1) 快速查詢
        # 格式：{ "ABC-1234": {"slot": "A01", "entry_time": datetime, "is_vip": bool} }
        self.lot_map = {}
        # 核心資料結構 2：車位對照表 (dict)，記錄每個車位目前停放的車牌
        self.slots = {f"A{i:02d}": None for i in range(1, capacity + 1)}
        # 核心資料結構 3：進出歷史紀錄 (list / Queue 概念)
        self.history = []
        self.total_revenue = 0

    def normalize_plate(self, plate: str) -> str:
        """車牌格式標準化：去除空白並轉為大寫"""
        return plate.strip().upper()

    def in_lot(self, plate: str) -> bool:
        """檢查車牌是否已在場內 (Hash Table O(1) 查找)"""
        return plate in self.lot_map

    def is_full(self) -> bool:
        """檢查停車場是否已滿"""
        return len(self.lot_map) >= self.capacity

    def find_empty_slot(self):
        """尋找第一個空車位"""
        for slot_id, occupant in self.slots.items():
            if occupant is None:
                return slot_id
        return None

    def enter_lot(self, raw_plate: str, is_vip: bool = False):
        """
        功能 1 & 2：偵測車牌入場 + 阻擋重複入場 + 滿位阻擋
        回傳：(是否成功: bool, 訊息: str)
        """
        plate = self.normalize_plate(raw_plate)
        if not plate:
            return False, "請輸入有效的車牌號碼！"

        # 【評分項目：阻擋重複入場】
        if self.in_lot(plate):
            slot = self.lot_map[plate]["slot"]
            return False, f"【阻擋重複入場】車牌 {plate} 已在場內（車位 {slot}），禁止重複入場！"

        # 【加分防呆：車位已滿阻擋】
        if self.is_full():
            return False, "【車位已滿】目前無空餘車位，無法入場！"

        # 分配車位並寫入 Hash Table
        slot_id = self.find_empty_slot()
        entry_time = datetime.now()
        self.lot_map[plate] = {
            "slot": slot_id,
            "entry_time": entry_time,
            "is_vip": is_vip,
        }
        self.slots[slot_id] = plate

        vip_tag = " (VIP優惠)" if is_vip else ""
        return True, (
            f"【入場成功】歡迎光臨！\n"
            f"車牌：{plate}{vip_tag}\n"
            f"分配車位：{slot_id}\n"
            f"入場時間：{entry_time.strftime('%Y-%m-%d %H:%M:%S')}"
        )

    def calculate_fee(self, entry_time: datetime, exit_time: datetime, is_vip: bool = False):
        """
        功能 5：計算停車時間與金額
        規則：未滿 15 分鐘免費；超過後每小時 40 元（不足 1 小時以 1 小時計）；VIP 享 8 折
        """
        duration_seconds = max(0, (exit_time - entry_time).total_seconds())
        duration_minutes = int(duration_seconds // 60)

        if duration_minutes < 15:
            fee = 0
        else:
            hours = math.ceil(duration_minutes / 60)
            fee = hours * self.hourly_rate
            if is_vip:
                fee = int(fee * 0.8)  # VIP 八折

        return duration_minutes, fee

    def exit_lot(self, raw_plate: str, demo_extra_minutes: int = 0):
        """
        功能 3、4、5：偵測車牌出場 + 阻擋不在場車牌出場 + 結算時間與金額
        demo_extra_minutes：方便錄製 Demo 影片時模擬停放較長時間
        """
        plate = self.normalize_plate(raw_plate)
        if not plate:
            return False, "請輸入有效的車牌號碼！"

        # 【評分項目：阻擋不在場車牌出場】
        if not self.in_lot(plate):
            return False, f"【阻擋異常出場】查無車牌 {plate} 的入場紀錄，禁止放行！"

        # 取出資料並計算費用
        record = self.lot_map[plate]
        slot_id = record["slot"]
        entry_time = record["entry_time"]
        is_vip = record["is_vip"]
        exit_time = datetime.now() + timedelta(minutes=demo_extra_minutes)

        duration_min, fee = self.calculate_fee(entry_time, exit_time, is_vip)

        # 從 Hash Table 移除、釋放車位、累加營收與寫入歷史紀錄
        del self.lot_map[plate]
        self.slots[slot_id] = None
        self.total_revenue += fee

        log_entry = {
            "plate": plate,
            "slot": slot_id,
            "entry": entry_time.strftime("%H:%M:%S"),
            "exit": exit_time.strftime("%H:%M:%S"),
            "minutes": duration_min,
            "fee": fee,
            "vip": "是" if is_vip else "否",
        }
        self.history.insert(0, log_entry)

        vip_note = "（已套用 VIP 8折）" if is_vip else ""
        return True, (
            f"【出場結算完成】一路順風！\n"
            f"車牌：{plate}（原車位 {slot_id}）\n"
            f"入場時間：{entry_time.strftime('%H:%M:%S')}\n"
            f"出場時間：{exit_time.strftime('%H:%M:%S')}\n"
            f"總停車時間：{duration_min} 分鐘\n"
            f"應繳金額：NT$ {fee} 元 {vip_note}"
        )

    def query_vehicle(self, raw_plate: str):
        """【加分功能】查詢特定車牌目前在場狀態"""
        plate = self.normalize_plate(raw_plate)
        if not self.in_lot(plate):
            return False, f"查無車牌 {plate} 目前在場內的資料。"
        info = self.lot_map[plate]
        elapsed = int((datetime.now() - info["entry_time"]).total_seconds() // 60)
        return True, (
            f"車牌：{plate}\n"
            f"停放車位：{info['slot']}\n"
            f"入場時間：{info['entry_time'].strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"目前已停放：{elapsed} 分鐘\n"
            f"身分：{'VIP 會員' if info['is_vip'] else '一般臨停'}"
        )


# ==========================================
# 圖形化使用者介面 (Frontend / View)
# ==========================================
class ParkingLotGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("115-1 資料結構期末專案 - 智慧停車場管理系統")
        self.root.geometry("920x620")
        self.root.configure(bg="#F4F6F9")

        self.system = ParkingLotSystem(capacity=10, hourly_rate=40)
        self.slot_labels = {}

        self._build_ui()
        self.refresh_ui()

    def _build_ui(self):
        # 頂部狀態列
        header = tk.Frame(self.root, bg="#1E3A8A", pady=12, padx=16)
        header.pack(fill=tk.X)

        tk.Label(
            header, text="智慧停車場管理系統", font=("Microsoft JhengHei", 16, "bold"),
            fg="white", bg="#1E3A8A"
        ).pack(side=tk.LEFT)

        self.status_label = tk.Label(
            header, text="", font=("Microsoft JhengHei", 11, "bold"),
            fg="#FDE047", bg="#1E3A8A"
        )
        self.status_label.pack(side=tk.RIGHT)

        # 主內容區（左右分欄）
        main_frame = tk.Frame(self.root, bg="#F4F6F9", padx=16, pady=12)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 左側：操作面板 + 系統訊息
        left_frame = tk.Frame(main_frame, bg="#F4F6F9", width=360)
        left_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 14))

        ctrl_box = tk.LabelFrame(
            left_frame, text=" 車牌進出偵測與操作 ", font=("Microsoft JhengHei", 11, "bold"),
            bg="white", padx=14, pady=12
        )
        ctrl_box.pack(fill=tk.X, pady=(0, 12))

        tk.Label(ctrl_box, text="請輸入車牌號碼（例如 ABC-1234）：", font=("Microsoft JhengHei", 10), bg="white").pack(anchor="w")
        self.plate_entry = tk.Entry(ctrl_box, font=("Consolas", 14, "bold"), justify="center")
        self.plate_entry.pack(fill=tk.X, pady=6)

        self.vip_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            ctrl_box, text="VIP 會員（享停車費 8 折優惠）", variable=self.vip_var,
            font=("Microsoft JhengHei", 10), bg="white"
        ).pack(anchor="w", pady=(0, 8))

        # Demo 測試用：模擬停車分鐘數
        sim_frame = tk.Frame(ctrl_box, bg="white")
        sim_frame.pack(fill=tk.X, pady=(0, 10))
        tk.Label(sim_frame, text="Demo 模擬額外停放(分)：", font=("Microsoft JhengHei", 9), bg="white", fg="#555").pack(side=tk.LEFT)
        self.sim_min_var = tk.IntVar(value=0)
        tk.Spinbox(sim_frame, from_=0, to=1440, increment=30, textvariable=self.sim_min_var, width=7).pack(side=tk.LEFT, padx=4)

        btn_frame = tk.Frame(ctrl_box, bg="white")
        btn_frame.pack(fill=tk.X)

        btn_frame = tk.Frame(ctrl_box, bg="white")
        btn_frame.pack(fill=tk.X)

       
        ttk.Button(
            btn_frame, text="偵測車牌入場", command=self.handle_enter
        ).pack(fill=tk.X, pady=4, ipady=4)

        ttk.Button(
            btn_frame, text="偵測車牌出場 & 結算", command=self.handle_exit
        ).pack(fill=tk.X, pady=4, ipady=4)

        ttk.Button(
            btn_frame, text="查詢在場車輛", command=self.handle_query
        ).pack(fill=tk.X, pady=4, ipady=4)
       

        # 系統即時回饋區
        # 系統即時回饋區
        msg_box = tk.LabelFrame(
            left_frame, text=" 系統即時訊息 / 收據 ", font=("Microsoft JhengHei", 11, "bold"),
            bg="white", padx=12, pady=10
        )
        msg_box.pack(fill=tk.BOTH, expand=True)

        self.msg_label = tk.Label(
            msg_box, text="系統已就緒，請輸入車牌進行操作。\n\n費率：未滿15分免費，\n每小時 NT$40（VIP 8折）。",
            font=("Microsoft JhengHei", 10), bg="white", justify="left", anchor="nw", wraplength=310
        )
        self.msg_label.pack(fill=tk.BOTH, expand=True)

        # 右側：車位視覺化地圖 + 歷史紀錄表格
        right_frame = tk.Frame(main_frame, bg="#F4F6F9")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        map_box = tk.LabelFrame(
            right_frame, text=" 即時車位狀態圖（綠：空位 / 紅：已停放） ",
            font=("Microsoft JhengHei", 11, "bold"), bg="white", padx=10, pady=10
        )
        map_box.pack(fill=tk.X, pady=(0, 12))

        grid_frame = tk.Frame(map_box, bg="white")
        grid_frame.pack(fill=tk.X)

        for idx, slot_id in enumerate(self.system.slots.keys()):
            r, c = divmod(idx, 5)
            lbl = tk.Label(
                grid_frame, text=f"{slot_id}\n空位", width=11, height=3,
                font=("Microsoft JhengHei", 9, "bold"), relief="ridge", bd=2
            )
            lbl.grid(row=r, column=c, padx=5, pady=5, sticky="nsew")
            grid_frame.columnconfigure(c, weight=1)
            self.slot_labels[slot_id] = lbl

        # 歷史進出與營收紀錄
        hist_box = tk.LabelFrame(
            right_frame, text=" 出場結算歷史紀錄 ", font=("Microsoft JhengHei", 11, "bold"),
            bg="white", padx=10, pady=8
        )
        hist_box.pack(fill=tk.BOTH, expand=True)

        cols = ("plate", "slot", "entry", "exit", "minutes", "vip", "fee")
        self.tree = ttk.Treeview(hist_box, columns=cols, show="headings", height=8)
        headers = {
            "plate": ("車牌", 95), "slot": ("車位", 55), "entry": ("入場", 75),
            "exit": ("出場", 75), "minutes": ("分鐘", 55), "vip": ("VIP", 45), "fee": ("金額", 70)
        }
        for col, (text, width) in headers.items():
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor="center")
        self.tree.pack(fill=tk.BOTH, expand=True)

    def handle_enter(self):
        plate = self.plate_entry.get()
        success, msg = self.system.enter_lot(plate, is_vip=self.vip_var.get())
        self.msg_label.config(text=msg, fg="#15803D" if success else "#B91C1C")
        if not success:
            messagebox.showwarning("入場阻擋", msg)
        else:
            self.plate_entry.delete(0, tk.END)
        self.refresh_ui()

    def handle_exit(self):
        plate = self.plate_entry.get()
        extra_min = self.sim_min_var.get()
        success, msg = self.system.exit_lot(plate, demo_extra_minutes=extra_min)
        self.msg_label.config(text=msg, fg="#1D4ED8" if success else "#B91C1C")
        if not success:
            messagebox.showwarning("出場阻擋", msg)
        else:
            self.plate_entry.delete(0, tk.END)
        self.refresh_ui()

    def handle_query(self):
        plate = self.plate_entry.get()
        success, msg = self.system.query_vehicle(plate)
        self.msg_label.config(text=msg, fg="#1E40AF" if success else "#B91C1C")

    def refresh_ui(self):
        # 更新頂部統計
        used = len(self.system.lot_map)
        avail = self.system.capacity - used
        self.status_label.config(
            text=f"剩餘車位：{avail} / {self.system.capacity}   |   累計營收：NT$ {self.system.total_revenue}"
        )

        # 更新車位視覺化格子
        for slot_id, occupant in self.system.slots.items():
            lbl = self.slot_labels[slot_id]
            if occupant is None:
                lbl.config(text=f"{slot_id}\n空位", bg="#DCFCE7", fg="#166534")
            else:
                lbl.config(text=f"{slot_id}\n{occupant}", bg="#FEE2E2", fg="#991B1B")

        # 更新歷史紀錄表
        for item in self.tree.get_children():
            self.tree.delete(item)
        for rec in self.system.history:
            self.tree.insert("", tk.END, values=(
                rec["plate"], rec["slot"], rec["entry"], rec["exit"],
                rec["minutes"], rec["vip"], f"${rec['fee']}"
            ))


if __name__ == "__main__":
    root = tk.Tk()
    app = ParkingLotGUI(root)
    root.mainloop()