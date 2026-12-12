# Báo cáo cá nhân · Day26 Release gate

## 1. Thông tin

- Họ tên: Đồng Ngọc Phúc. MSSV: `2A202603399`.
- Môi trường: Windows, Python 3.13.17.
- Dataset chính: `ds-e5cc312a58`, 20 ticket. Dataset peak: `ds-fe5f1db599`.
- Việc chọn dataset và hotfix theo MSSV giúp tái hiện đúng tình huống của từng học viên. Mock LLM dùng seed theo ticket nên cùng bundle và cùng ticket sẽ cho đầu ra nhất quán khi chạy lại. [Repository](https://github.com/dnphuc04/K5-Track2-DAY26-DongNgocPhuc-2A202603399-LLMOps-AgentOps-Release-Observability)

## 2. CP1 · Trace Google ADK

Đã cài tool `say_hello`, attributes cho `hello-agent-request`, pipeline `researcher → writer` qua session state `research_facts`, và score `user-feedback` gắn vào ID được cấp trước của `adk-request`. Cả bốn ví dụ đã chạy trên Langfuse với Gemini 3.1 Flash-Lite.

| Ví dụ | Trace ID và bằng chứng |
|---|---|
| Tool `say_hello` | `2085f12c30534e4ba4d11a4887262457` · [Ảnh](../../submission/evidence/cp1-hello-tool.png) |
| `hello-agent-request` với tags `google-adk`, `cookbook` và metadata `example=named-trace` | `2b8217c8b65edba9fce0eda1bbdfdd61` · [Ảnh](../../submission/evidence/cp1-named-trace.png) |
| `research-pipeline` có spans `researcher` và `writer` | `87cf0041bf25acf9911f1037744a4c32` · [Ảnh](../../submission/evidence/cp1-research-pipeline.png) |
| `adk-request` có score NUMERIC `user-feedback = 1` | `4346e0e0088bc4535b6c1ac268153495` · [Ảnh](../../submission/evidence/cp1-scored-trace.png) |

Example 2 chạy `run_async()` bên trong phạm vi `propagate_attributes`, để các span con truy cập context chứa tên, tag và metadata. Cookbook lưu ý việc chuyển sang thread của sync runner ở các bản ADK trước có thể mất context. ADK 2.16.1 đã gọi `contextvars.copy_context()` trong sync runner, vì vậy nhận định đó phụ thuộc phiên bản. [Langfuse Cookbook](https://langfuse.com/integrations/frameworks/google-adk)

## 3. CP2 · Baseline và tính bất biến

Digest v1 là `sha256:417e8368e80dc27a`. `model`, `params`, `prompt` và `tools` tác động đến hành vi nên được chuẩn hóa và băm. `name`, `description` và `commit_message` là thông tin mô tả nên nằm ngoài digest. Trong bản sao thử nghiệm, đổi temperature 0.2 → 0.4 khiến CLI từ chối load v1 do digest thực tế `sha256:f7dfcfa415aa7535` khác registry. Nhãn `production` có thể dời giữa các version có digest đã biết.

Baseline v1 (version trace `v1-417e8368`) đạt score **73.3%** với category 90%, priority 60%, escalate 70%, JSON hợp lệ 100%, tool error 0%, p95 1,053 ms và chi phí 0.000065 USD/ticket. Priority yếu nhất. Ticket `T002` trả P3, nhãn đúng là P2, trace `927c5af1d31a739dd26f80040e6b7987`. Ticket `T012` trả P3, nhãn đúng là P1, trace `0c23b8767223030363a9fcc57160ca15`. [Ảnh T002](../../submission/evidence/v1-T002.png) · [Ảnh T012](../../submission/evidence/v1-T012.png) [Report baseline](../../submission/reports/eval-v1-417e8368.json) · [Ảnh lọc theo version](../../submission/evidence/v1-version-filter.png)

## 4. CP3 · Eval gate

- Eval v1 với `--limit 10` rồi chạy `gate` với baseline đầy đủ cho **INCONCLUSIVE**, exit 2, vì `candidate.n = 10 < 15`. Kết quả này cần thêm mẫu trước khi ra quyết định chất lượng. [Log gate 10 mẫu](../../submission/evidence/gate-limit10.txt)
- Eval `scratch/v1-temp.yaml` với temperature 0.8 rồi chạy `gate` với cùng baseline cho **FAIL**, exit 1. Có đủ 20 mẫu và 100% coverage. Score giảm từ 73.3% xuống 66.7%, mức giảm 6.67 điểm phần trăm vượt giới hạn 2 điểm. Bốn check còn lại đạt. Baseline làm mốc để phát hiện suy giảm ngay cả khi JSON và tool error đều đạt ngưỡng tuyệt đối. [Log gate temperature](../../submission/evidence/gate-temperature.txt)

## 5. CP4 · Candidate và phát hành

v2 `sha256:47b38a857f4e66cc` thêm tiêu chí P1–P3 theo tác động và thời hạn xử lý, cùng quy tắc chuyển cấp khi cần điều phối khẩn hoặc vượt quyền tuyến đầu. Ticket T002 chuyển từ P3 ở v1 (trace `927c5af1d31a739dd26f80040e6b7987`) sang P2 đúng ở v2 (trace `e3011a2d2f0586524f3117816e2b1e4a`). [Ảnh v1](../../submission/evidence/v1-T002.png) · [Ảnh v2](../../submission/evidence/v2-T002.png) T012 vẫn sai priority. [Baseline lúc promote](../../submission/reports/rel-fe24332636-baseline.json) · [Candidate lúc promote](../../submission/reports/rel-fe24332636-candidate.json)

| Metric | v1 | v2 |
|---|---:|---:|
| Score | 73.3% | 88.3% |
| Category | 90% | 90% |
| Priority | 60% | 80% |
| Escalate | 70% | 95% |
| JSON hợp lệ / tool error | 100% / 0% | 100% / 0% |
| p95 | 1,053.0 ms | 1,065.8 ms |
| Chi phí mỗi ticket | $0.000065 | $0.000070 |

p95 tăng 1.22% (policy cho phép 30%), chi phí tăng 7.69% (policy cho phép 100%). `rel-e79d0e619c` PAUSED do `--judge-timeout 0.3` khiến coverage chỉ 55% cả hai bên, dưới ngưỡng 90%. `rel-fe24332636` PROMOTED khi coverage đạt 100% và cả năm check đạt. [Gate pause](../../submission/reports/rel-e79d0e619c-gate.json) · [Gate promote](../../submission/reports/rel-fe24332636-gate.json) · [PR v2](https://github.com/dnphuc04/K5-Track2-DAY26-DongNgocPhuc-2A202603399-LLMOps-AgentOps-Release-Observability/pull/1)

CI GitHub v2 PASS và PR đã merge. [Ảnh check xanh](../../submission/evidence/github-v2-check.png)

## 6. CP5 · Sự cố hotfix

| Giờ GMT+7, 12/12/2026 | Sự kiện | Release ID |
|---|---|---|
| 23:44:05 | Promote v2 | `rel-fe24332636` |
| 23:44:14 | Gate chặn v3 | `rel-23edb152b5` |
| 23:44:21 | Override mô phỏng yêu cầu khẩn của Sales, `INC-26399` | `rel-0d70b4ea11` |
| Giữa override và rollback | Eval production v3 xác nhận tool error 100% và score 78.3% | `eval-v3-hotfix-a07047d2.json` |
| 23:44:29 | Dời nhãn về v2 | `rel-9ca34f2279` |

Hotfix `sha256:a07047d2f1c6e5cc` đổi tham số `lookup_order` từ `order_id` thành `orderId`. Backend cần `order_id`, khiến toàn bộ lần gọi tool trong mẫu lỗi. Ở T001 và T002, v2 phân loại đúng P2 và mất khoảng 1,022 ms và 1,021 ms. v3 báo `tool_error: true`, trả P3 và mất khoảng 2,042 ms và 2,041 ms. Hai trace v3 có version `v3-a07047d2`: T001 `5a59f181d8d23da349c22f9a3364abaa` và T002 `d441ca70a22d649d6730fefe613ac3e0`. [Ảnh T001](../../submission/evidence/v3-T001.png) · [Ảnh T002](../../submission/evidence/v3-T002.png) Priority tụt từ 80% xuống 50%, p95 tăng từ khoảng 1,066 ms lên 2,086 ms. [Diff](../../submission/evidence/hotfix-diff.txt) · [Eval sau override](../../submission/reports/eval-v3-hotfix-a07047d2.json)

Gate ghi tool error **100% > 5%**, score drop **10 điểm > 2 điểm** và p95 ratio **1.957 > 1.3**. Policy chỉ có check tuyệt đối vẫn bắt được sự cố qua tool error. JSON hợp lệ vẫn đạt 100%, chi phí ratio 1.0. [Gate BLOCKED](../../submission/reports/rel-23edb152b5-gate.json)

Override dùng tên `emergency-promotion-v1`, lý do “Diễn tập yêu cầu phát hành khẩn của Sales” và ticket `INC-26399`. Quy trình vận hành có thể yêu cầu người trực và chủ dịch vụ đồng duyệt, chỉ định thời hạn override, điều kiện rollback và người theo dõi. Kiểm tra hợp đồng tool với backend trước khi gate sẽ phát hiện sai tên tham số sớm.

Lệnh rollback dùng `rollback --to-version 2 --reason "Khôi phục chất lượng phân loại sau hotfix" --ticket INC-26399`. CLI rollback mất 2.25 giây, gồm khởi động Python và cập nhật Langfuse. Audit ghi v3 giữ nhãn khoảng tám giây, gồm cả eval xác nhận. Rollback tham chiếu version đã đăng ký và ghi audit, nên tránh được thời gian build, deploy và khởi động lại ứng dụng. [Audit](../../release/audit_log.jsonl) · [Trạng thái cuối](../../submission/evidence/release-status.txt)

GitHub Actions của PR hotfix trả FAIL ở bước eval gate. PR được giữ mở để lưu bằng chứng. [PR v3](https://github.com/dnphuc04/K5-Track2-DAY26-DongNgocPhuc-2A202603399-LLMOps-AgentOps-Release-Observability/pull/2) · [Ảnh check đỏ](../../submission/evidence/github-v3-check.png)

## 7. Bonus

- **Canary.** Hai test xác nhận session còn mở giữ cohort khi tăng 5% → 25% → 50%, và abort chỉ đưa session mới về stable trong khi trả danh sách canary cần drain. Bucket cố định vẫn có thể rơi vào ngưỡng mới, ví dụ bucket 15 từ stable ở 5% thành canary ở 25%. Do đó lưu assignment đến khi session kết thúc. [Test canary](../../tests/test_my_canary.py)
- **Drift.** PSI 1.4795, mức drift. Tỷ trọng giao trễ tăng từ 30.0% lên 57.5%, hàng hỏng giảm từ 35.0% xuống 5.0%. Với cùng digest v2, score tổng vẫn 88.3%, category giảm 90% → 80%, priority tăng 80% → 90% và JSON hợp lệ giảm 100% → 95%. Xem từng metric cùng PSI vì trung bình có thể che biến động trái chiều. Có thể theo dõi ở PSI ≥ 0.1 và cảnh báo khi PSI > 0.2 lặp lại qua các cửa sổ đủ mẫu. [Log drift](../../submission/evidence/drift.txt) · [Report peak](../../submission/reports/eval-v2-peak.json)

## 8. Khó khăn và tự đánh giá

Windows trả `[WinError 5] Access is denied` cho thư mục tạm mặc định của pytest. Chạy lại với `python -m pytest -q --basetemp .venv/day26-pytest` cho 11 test đạt. Gemini ở lần đầu trả 429 khi chạm ngưỡng 5 request/phút của model mặc định. Sau khi chạy lại bằng `GEMINI_MODEL=gemini-3.1-flash-lite`, cả bốn ví dụ kết thúc và Langfuse ghi nhận score. Các report CP2–CP5 được chạy lại với trace sau khi xác thực Langfuse. [Log lỗi quota](../../submission/evidence/cp1-adk.txt) · [Log thành công](../../submission/evidence/cp1-adk-success.txt)

Tự chấm dự kiến theo minh chứng hiện có: C1 10/10, C2 15/15, C3 25/25, C4 20/20, C5 20/20, C6 7/10 và bonus 10/10. Điểm chính dự kiến 97/100, chờ kết quả test ẩn và bước nộp LMS. Trường hợp hotfix cho thấy JSON hợp lệ hoàn toàn vẫn có thể đi cùng mức lỗi tool 100%, vì vậy cần xem từng check và audit riêng.

## 9. Tài liệu tham khảo

- Đề bài, checkpoint và rubric của Day26.
- Tài liệu về Workflow và cách gắn score theo trace ID. [Google ADK Workflow](https://github.com/google/adk-python/blob/main/docs/guides/workflow/workflow/index.md) · [Langfuse Scores SDK](https://langfuse.com/docs/evaluation/evaluation-methods/scores-via-sdk)

## 10. Ghi nhận đóng góp

- **Phần học viên trực tiếp thực hiện.** Đăng nhập Langfuse, tạo project `Lab-track2-day26` và tạo khóa cấp project, lưu khóa vào `.env`. Thiết kế candidate v2 chạy test và CLI, chạy diễn tập hotfix, override và rollback, thu thập trace và ảnh minh chứng, thao tác GitHub và soạn báo cáo dựa trên các kết quả thực tế.
- **Phần Codex thực hiện.** Codex hướng dẫn học viên cài và hiểu các TODO CP1–CP4 và hai phần bonus.