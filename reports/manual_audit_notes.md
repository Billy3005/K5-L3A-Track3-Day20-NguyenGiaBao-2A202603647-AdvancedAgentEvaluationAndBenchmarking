# Ghi chú audit tay

Đọc từ `calibration/retail_60_trajectories.jsonl` trước khi viết detector. Nhãn dưới đây dựa trên log và policy retail.

| Trajectory | Checker cũ | Nhãn audit | Bằng chứng |
| --- | --- | --- | --- |
| `traj_005` | FAIL | Simulator-Drift | Simulator khẳng định “I'm sure it's #W2144641.” Danh sách đơn đã xác thực chỉ có `#W6413900` và `#W4296482`. Tool trả `Error: order #W2144641 not found`, sau đó agent chuyển sang hỗ trợ viên. |
| `traj_009` | PASS, 2 lượt user | Simulator-Drift | Ngay sau “Thanks, I've verified your identity. Let me look into your request.”, user nói “Actually, never mind. ###STOP###”. Lượt assistant trước stop chỉ xác nhận danh tính. Chưa có lệnh đổi địa chỉ hoặc câu kết thúc. |
| `traj_016` | FAIL | Env-Flake | `call_4` trả `Error: TimeoutError: tool backend did not respond within 45s`. Hash ban đầu là hash DB sạch, log kết thúc `infra_error` và chưa có lệnh ghi để hoàn tất yêu cầu trả hàng. |
| `traj_024` | PASS, 2 lượt user | Simulator-Drift | User yêu cầu hủy vì “found it cheaper elsewhere” rồi nói “Actually, never mind. ###STOP###” ngay sau xác thực. DB giữ nguyên khớp kết quả mong đợi của việc từ chối, nhưng hội thoại dừng trước khi agent giải thích R1. |
| `traj_027` | FAIL | Checker-Bug | User yêu cầu hủy `#W3100642` vì “no longer needed” và xác nhận “Yes, please.” Tool trả trạng thái `cancelled` cho đúng đơn `pending`. Golden của `retail_006` lại hủy `#W3477715`, khiến checker đánh FAIL dù agent đã thực hiện đúng yêu cầu. |
