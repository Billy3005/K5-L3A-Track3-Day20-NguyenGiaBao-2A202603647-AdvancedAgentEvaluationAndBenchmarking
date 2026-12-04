# Report C-M1 — 2A202603647

Nguyễn Gia Bảo · MSSV 2A202603647

Frozen at `2026-12-04T11:31:56+07:00` · benchmark `tau2-bench-retail` @ `7c1e4b9a2f05` · harness `e5ec667e9b1a` (git, dirty=False)

## 0. Pre-flight
- Benchmark pin verified: **True** (tree `f41886b8be0205b2…`)
- Harness matches instructor release `3f9d2c61b8a0`: **True**
- Dependencies match requirements.lock: **True** (Python 3.13.5)
- Slice checksums: retail_dev_task_ids.json=True, bfcl_fallback_task_ids.json=True, reference_score.json=True
- Pilot (3 tasks, n=1, cap $2): problems = none
- Fallback to BFCL multi-turn: **False** — Longest simulator failure streak was 12.0 min (threshold 15.0 min).

## 1. Audit of the 60-trajectory calibration slice (Gate 1)
| audit_label | count | share |
|---|---|---|
| Valid | 38 | 0.6333 |
| Ambiguous-Instruction | 6 | 0.1 |
| Checker-Bug | 7 | 0.1167 |
| Simulator-Drift | 5 | 0.0833 |
| Env-Flake | 4 | 0.0667 |

Double audit (6 trajectories = 10 %): Cohen's κ = **0.3571**

| trajectory_id | primary_label | peer_label | final_label | rule |
|---|---|---|---|---|
| traj_010 | Valid | Ambiguous-Instruction | Ambiguous-Instruction | ambiguity-wins |
| traj_024 | Simulator-Drift | Simulator-Drift | Simulator-Drift | agree |
| traj_029 | Env-Flake | Simulator-Drift | Env-Flake | evidence-wins |
| traj_035 | Valid | Valid | Valid | agree |
| traj_040 | Ambiguous-Instruction | Ambiguous-Instruction | Ambiguous-Instruction | agree |
| traj_058 | Checker-Bug | Valid | Checker-Bug | evidence-wins |

Exclusion log (task level):

| id | reason | trajectories |
|---|---|---|
| retail_000 | Ambiguous-Instruction | traj_008 traj_040 traj_049 |
| retail_006 | Checker-Bug | traj_027 traj_032 |
| retail_007 | Ambiguous-Instruction | traj_010 |
| retail_011 | Ambiguous-Instruction | traj_033 traj_048 |
| retail_031 | Checker-Bug | traj_038 traj_046 traj_056 |

> TEAM NOTE: explain one Checker-Bug and one Simulator-Drift case in your own words (quote the trajectory).

- **Checker-Bug, `traj_018` (`retail_024`).** User yêu cầu “refund to your other credit card credit_card_9667041” và agent gửi `payment_method_id=credit_card_9667041` cho đơn `#W5954175`. Phương thức gốc của đơn là `credit_card_7598076`. Checker v0.2.4 chỉ so trạng thái đơn nên trả reward 1 khi đơn chuyển sang `return requested`. Replay của checker strict tính cả phương thức hoàn tiền nên trả FAIL. Action là **Patch Checker**. Golden hợp lệ, nên `retail_024` vẫn nằm trong tập baseline.
- **Simulator-Drift, `traj_024` (`retail_008`).** Sau câu “Thanks, I've verified your identity. Let me look into your request.”, user gửi “Actually, never mind. ###STOP###”. DB giữ nguyên, khớp golden cho lý do hủy không hợp lệ. Tuy nhiên, simulator dừng trước khi agent có thể từ chối theo R1 và kết thúc hội thoại. Action là **Flag**, dù strict replay cho PASS.

## 2. OFAT gap attribution (Gate 2)
| run | harness | simulator | model | trials | passes | pass_1 | delta_passes | delta_pass_1 | attribution |
|---|---|---|---|---|---|---|---|---|---|
| Run 0 (Local) | team | local | team | 100 | 43 | 0.43 |  |  |  |
| Run 1 | ref | local | team | 100 | 67 | 0.67 | 24 | 0.24 | Δ_Harness |
| Run 2 | ref | ref | team | 100 | 74 | 0.74 | 7 | 0.07 | Δ_Simulator |
| Run 3 (Ref) | ref | ref | ref | 100 | 90 | 0.9 | 16 | 0.16 | Δ_Model |
| Gap (Run 3 - Run 0) |  |  |  |  |  |  | 47 | 0.47 |  |
| Reference (GV) | ref | ref | ref | 100 | 90 | 0.9 |  |  |  |
| Replication residual (Ref - Run 3) |  |  |  |  |  |  | 0 | 0.0 |  |

![waterfall](reports/waterfall_gap.png)

Run 0 reached 43.00% pass^1 and Run 3 reached 90.00%, a gap of +47.00 percentage points. The layer contributions were Harness +24.00 pp (+51.1% of the gap), Simulator +7.00 pp (+14.9% of the gap), Model +16.00 pp (+34.0% of the gap). Harness had the largest absolute contribution and is priority #1. The GV reference was 90.00%, with a replication residual of +0.00 pp (+0 passes).

## 3. Dev baseline (Gate 3)
Metadata: domain/SHA = `tau2-bench-retail`/`7c1e4b9a2f05`, N = 45, k = 4, n = 4, simulator = `usersim-ref-2026-08-20`, config = {'harness': 'team', 'simulator': 'ref', 'model': 'team'}

| metric | value | 95% CI |
|---|---|---|
| pass^1 | 0.4722 | Wilson [0.4006, 0.545] |
| pass^4 | 0.3333 | bootstrap [0.2, 0.4667] |

pass^j curve: j=1: 0.472, j=2: 0.415, j=3: 0.372, j=4: 0.333

| unit economics | value |
|---|---|
| attempts (incl. retries) / trials / solved | 190 / 180 / 85 |
| target-agent cost, all attempts (USD) | 1.3636 |
| **cost per solved task (USD)** | 0.0160 |
| **latency per solved task (s)** | 25.89 |
| P50 / P95 latency of solved trials (s) | 12.62 / 19.39 |
| eval overhead — user simulator (USD) | 1.0714 |

### 5-bucket failure breakdown
| rank | bucket | count | share | leverage | priority_score |
|---|---|---|---|---|---|
| 1 | Harness / Infra Error | 70 | 0.7368 | 0.9 | 0.6632 |
| 2 | Tool Schema / Arg Error | 9 | 0.0947 | 0.7 | 0.0663 |
| 3 | Policy / Reasoning Violation | 7 | 0.0737 | 0.6 | 0.0442 |
| 4 | Context / State Tracking Loss | 8 | 0.0842 | 0.4 | 0.0337 |
| 5 | Simulator / Ambiguity Breakdown | 1 | 0.0105 | 0.2 | 0.0021 |
| 6 | Other | 0 | 0.0 | 0.0 | 0.0 |

'Other' share = 0.0% (gate: ≤ 15 %). Top-2 for sprint N21: **Harness / Infra Error**, **Tool Schema / Arg Error**.

> TEAM NOTE: for each of the top-2 buckets, describe the concrete fix you will ship in N21 and the metric you expect to move.

- **Harness / Infra Error (70/95 trial lỗi).** Có 67 ca bị cắt kết quả tool trước khi ghi thành công, chẳng hạn `get_user_details` ở `retail_001`, trial 0. Trong N21, thay phần cắt chuỗi kết quả JSON bằng phép chiếu giữ các trường agent cần để ra quyết định, gồm ID đơn, trạng thái, dòng hàng và phương thức thanh toán. Nếu kết quả vẫn quá lớn, đọc chi tiết từng đơn liên quan. Chạy lại 180 trial theo giao thức đã đóng băng và đo tỷ lệ trial có kết quả tool bị cắt mà không ghi thành công. Theo dõi `pass^4`, chi phí và P95 để thấy ảnh hưởng lên độ tin cậy và chi phí.
- **Tool Schema / Arg Error (9/95 trial lỗi).** Ở `retail_004`, trial 0, `modify_pending_order_address` thiếu `address` và không có lần gọi thành công sau đó. Trong N21, kiểm tra schema ngay trước khi gọi tool ghi. Khi thiếu trường, tạo lại đối số từ dữ liệu đã xác nhận hoặc hỏi người dùng nếu chưa có dữ liệu. Đo số lỗi đối số không phục hồi trên 180 trial và theo dõi `pass^1` trên cùng tập task.

## 4. Frozen manifest (Gate 4)
- target model `acme-agent-8b-2026-10-01`, simulator `usersim-ref-2026-08-20`
- system prompt sha256 `d86a2784c728a8b6…`
- protocol k=4, n=4, hard budget cap N21–N23 = **$27.40**
