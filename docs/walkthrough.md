# Walkthrough: một dự án mẫu từ đầu đến cuối

Giả lập một dự án thật với factory **0.3.0** (`b9a5ce4`): làm app **Mintly Notes**, một app ghi chú offline
tương đương chức năng với app tham chiếu `com.example.refnotes` 4.2.0 trên emulator `emulator-5554`. Trang
đi từ lúc tạo folder và repo cho tới khi G5 được duyệt. Mỗi command ghi rõ chạy ở đâu, agent làm gì, output
mong đợi và việc bạn cần làm.

| Nhãn | Nghĩa |
|---|---|
| **[THẬT]** | output lấy từ lần bootstrap demo chạy ngày 2026-12-02 trên commit `b9a5ce4` (`factoryctl new`, `factory status`, `next`, `pending`) |
| **[MÔ PHỎNG]** | bước chưa chạy thật; output được mô phỏng đúng theo định dạng của skill |
| **Bạn quyết định** | chỉ bạn mới ghi được quyết định này, qua `/app-approve` |

Android, Figma và MCP chưa được kiểm thử trong factory. Danh sách command đầy đủ:
[`command-reference.md`](command-reference.md). Bản trang web: [Factory Command Walkthrough](https://claude.ai/artifact/JdPR1eNWXiz5JN4X1bLUh2) (riêng tư).

## 1. Folder và repository
Factory và mỗi product là các git repo **riêng biệt, đặt cạnh nhau**. Product không nằm bên trong factory,
cũng không dùng submodule. `factoryctl new` sẽ từ chối nếu đích nằm trong một git repo khác hoặc không rỗng.

```text
~/Documents/Collabs/
├── AI-Factory/                 # Factory repo (remote: github-personal:hautc11/ai-app-factory)
│   ├── .claude/skills/          # /factory-new, /factory-update, /factory-doctor, /factory-feedback, /factory-design-system
│   ├── product-template/        # khung cài vào mỗi product
│   ├── foundation/              # workflow, standards, design system, android-starter
│   └── tools/                   # factoryctl.py, factory.py, adb, design-tokens
└── products/                   # folder thường, KHÔNG phải git repo
    └── mintly-notes/           # Product repo độc lập: git riêng, mặc định chỉ local
        ├── CLAUDE.md, PRODUCT.md
        ├── .claude/             # rules, 15 skill /app-*, 8 reviewer agent (do factory quản lý)
        ├── .factory/            # bin/ (factory, devicectl, dstokens, init-android), foundation/, manifest.yaml, product.yaml
        ├── 00-intake/ … 07-release/   # artifact của từng phase (product sở hữu)
        ├── gates/ changes/ reviews/ _views/
        ├── status.yaml decisions.yaml questions.yaml
        └── app/                 # chỉ xuất hiện từ P5 (/app-implement task đầu tiên)
```

| Việc | Làm một lần |
|---|---|
| Tạo folder chứa product | `mkdir -p ~/Documents/Collabs/products` |
| Git identity cho factory | Đặt ở mức repo (`git config user.name/email` trong AI-Factory, không global). Identity này được copy vào commit bootstrap của product. |
| Remote cho product | Mặc định không có. Chỉ thêm khi bạn đồng ý rõ ràng một URL (`--remote <url> --approve-remote`) hoặc tự thêm sau. |
| Figma | Figma Desktop Bridge cấu hình ở mức user, không bao giờ nằm trong repo. Product chỉ lưu tham chiếu file và node trong `03-design/design-map.yaml` ([`mcp-setup.md`](mcp-setup.md)). |

## 2. Toàn cảnh flow
Bạn chỉ cần lặp lại `/app-next`. Mỗi lần nó chạy đúng một bước và dừng ở mọi điểm cần bạn quyết định.
`/app-approve` là cách duy nhất để ghi quyết định đó.

```mermaid
flowchart TD
  A["/factory-new Mintly Notes<br/>(trong AI-Factory)"] --> B["cd products/mintly-notes<br/>claude"]
  B --> P0["/app-next → /app-init (P0)"] --> G0{{"G0 · /app-approve"}}
  G0 --> D["/app-next → /app-discover<br/>batch B1, B2, … (checkpoint)"]
  D -->|frontier còn| D
  D -->|frontier rỗng hoặc bạn chấp nhận coverage| AN["/app-next → /app-analyze (P1 xong)"]
  AN --> SP["/app-next → /app-spec (P2)"] --> G1{{"G1 · /app-approve"}}
  G1 --> DC1["/app-next → /app-design DC1<br/>visual direction"] --> C1{{"DC1 · /app-approve"}}
  C1 --> DCn["/app-next → /app-design DC2…n<br/>mỗi lần một flow"] --> Cn{{"DCn · /app-approve"}}
  Cn -->|còn flow| DCn
  Cn -->|xong| G2{{"G2 · /app-approve"}}
  G2 --> PL["/app-next → /app-plan"] --> TD["/app-next → /app-test-design"] --> G3{{"G3 · /app-approve"}}
  G3 --> IM["/app-next → /app-implement<br/>mỗi lần một task T-###"]
  IM -->|còn task| IM
  IM -->|hết task, P5 complete| VE["/app-next → /app-verify<br/>test · BUG/RCA · rework · regression · equivalence"]
  VE -->|lỗi implementation| IM
  VE --> G4{{"G4 · /app-approve"}}
  G4 --> RE["/app-next → /app-release (P7)"] --> G5{{"G5 · /app-approve"}} --> DONE(["/app-next → done"])
```

G1 duyệt chung P1 và P2. G4 duyệt chung P5 và P6. Bạn có thể chạy `/app-review` và `/app-status` bất cứ lúc
nào. `/app-change` dùng khi muốn sửa thứ đã được duyệt (mục 4).

## 3. Từng bước, với output mong đợi

### SETUP · Tạo product repo
**Factory** · `/factory-new Mintly Notes` **[THẬT]**

Agent dò thiết bị (`devicectl devices`). Nếu bạn đã nêu tên package tham chiếu thì đọc thêm metadata của nó
(versionName/Code). Sau đó agent hỏi **một lần** những gì còn thiếu: xác nhận tên, folder đích, tên người
duyệt (chỉ ghi nếu chính bạn nói). Tiếp theo chạy dry-run, rồi tạo repo và kiểm tra.

> **Bạn trả lời:** "Đích ~/Documents/Collabs/products/mintly-notes, app tham chiếu com.example.refnotes,
> người duyệt hautc11, chưa cần remote."

```text
$ factoryctl.py new ~/Documents/Collabs/products/mintly-notes --name "Mintly Notes" \
    --reference-package com.example.refnotes --reference-version 4.2.0 \
    --device emulator-5554 --device-model "Pixel 9a (AVD)" --approver-name hautc11 --dry-run
DRY RUN — would create …/products/mintly-notes (mintly-notes, "Mintly Notes") from factory 0.3.0 (b9a5ce458731): 37 seeded + 215 managed files

$ (same command, without --dry-run)
created …/products/mintly-notes  (mintly-notes, factory 0.3.0 @ b9a5ce458731)
  files: 37 seeded, 215 managed; python: {'mode': 'local-pointer', 'interpreter': '…/AI-Factory/.venv/bin/python'}
  git: initialized, committed 78b74de; remote: none (local only)
  check-foundation  exit 0: 0 error(s), 0 warning(s), 5 info
  check             exit 0: 0 error(s), 0 warning(s), 0 info
  doctor            exit 0: 0 error(s), 0 warning(s), 1 info
  next              exit 0: run_skill: P0 is in_progress; continue with /app-init (outputs not complete) [skill app-init]
next: open Claude Code in the new folder and run /app-next
```
Git của product: `78b74de mintly-notes: P0 bootstrap from 0.3.0 (b9a5ce458731)`. Lịch sử riêng, không có remote.

**Terminal** · mở Claude Code trong product repo. Từ đây mọi command đều là `/app-*`.
```bash
cd ~/Documents/Collabs/products/mintly-notes && claude
```

**Product** · `/app-status` **[THẬT]**
```text
mintly-notes — current phase P0 — factory 0.3.0 (b9a5ce458731)
  P0 Intake & authorization           in_progress  G0
  P1 Reference discovery              not_started  G1
  P2 Functional specification         not_started  G1
  P3 Product design                   not_started  G2
  P4 Architecture, plan & test cases  not_started  G3
  P5 Implementation                   not_started  G4
  P6 Verification                     not_started  G4
  P7 Release preparation              not_started  G5
open questions: —
open change requests: —
factory.py check: 0 error(s), 0 warning(s)
next action: Complete 00-intake/product-brief.md and 00-intake/authorization.md
next: /app-init (P0 is in_progress; continue with /app-init (outputs not complete))
```

### P0 · Intake và authorization → G0
**Product** · `/app-next` **[MÔ PHỎNG]**

`factory next` trả về `run_skill app-init`. Agent đọc `/app-init` rồi điền `product-brief.md` (scope, thiết
bị, phiên bản app tham chiếu) và `authorization.md` (hoạt động nào được phép, ví dụ static analysis). Thông
tin còn thiếu thì agent hỏi bạn. Sau đó chuẩn bị `gates/G0.md` và dừng lại.
```text
run_skill: P0 is in_progress; continue with /app-init
…
G0 prepared: gates/G0.md (status: pending) · fingerprints 2 files · gatecheck pass
commit 1a2b3c4  mintly-notes: P0 intake and G0 package
next: human_decision — run /app-approve
```

**Product** · `/app-approve` · **Bạn quyết định** **[MÔ PHỎNG]**

Không cần tham số: agent tự tìm mục đang chờ duyệt (`factory pending`), hiện tóm tắt kèm kết quả gatecheck,
rồi hỏi approve / reject / approve with conditions. Tên người duyệt lấy theo tên đã đăng ký; lời bạn nói
được ghi nguyên văn.
```text
pending: G0 (P0 Intake & authorization) — gatecheck pass, 6/6 checklist items
registered approver: hautc11
bạn: "Approve G0"
recorded G0: approved by hautc11 on 2026-12-03 — "Approve G0" (factory 0.3.0)
commit 5d6e7f8  mintly-notes: G0 decision
next: run_skill app-discover (P1 batch B1)
```

### P1 · Discovery theo checkpoint → Analyze
**Product** · `/app-next` (lặp lại) **[MÔ PHỎNG]**

Mỗi lần chạy, `/app-discover` khám phá **một batch** trên thiết bị đã khóa trong brief: launch, observe,
điều hướng bằng dữ liệu giả lập. `exploration-state.yaml` được lưu sau mỗi màn hình (visited, frontier,
edges, coverage); evidence được curate thành `EV-###`. Xong batch thì dừng. Context bị đầy cũng không mất
tiến độ.
```text
run_skill: P1 discovery batch B1 (area: Notes list)
observed 9 screens/states · EV-001…EV-014 · frontier: 11 untried actions on 4 screens
coverage: Notes list 100% · Editor 40% · Settings 0%
commit 9a8b7c6  mintly-notes: P1 discovery batch B1
next: run_skill app-discover (batch B2)        # …B2, B3 tương tự
```
> **Tùy chọn:** nếu không muốn khám phá hết, bạn nói "Chấp nhận coverage hiện tại, bỏ phần Backup cloud".
> Agent ghi `DEC-###` (scope) bằng chính lời bạn và đặt `coverage_accepted`. Agent không bao giờ tự quyết điều này.

**Product** · `/app-next` **[MÔ PHỎNG]**

Frontier đã rỗng (hoặc coverage đã được chấp nhận), nên agent chạy `/app-analyze`: lập model màn hình/trạng
thái (`screens.yaml`), viết discovery report và ghi câu hỏi mở. Sau đó reviewer độc lập kiểm tra, và P1
complete. Không có gate riêng ở đây vì G1 duyệt chung với P2.
```text
run_skill: app-analyze — exploration closed (frontier empty)
screens.yaml: 14 S / 31 ST · Q-001 (sync conflict behaviour unknown)
review: reviews/app-analyze-01.md — pass (analysis-reviewer)
P1 complete · commit …  mintly-notes: P1 analysis
next: run_skill app-spec
```

### P2 · Functional spec → G1
**Product** · `/app-next` **[MÔ PHỎNG]**

`/app-spec` viết `spec.yaml` (F/FL/BR/E/NFR, mỗi mục đều có basis và evidence) và `functional-spec.md`. Các
tính năng cần backend được quyết định là local, import/export hay descope. Sau đó spec-reviewer kiểm tra và
agent chuẩn bị G1.
```text
spec.yaml: F-001…F-012 · FL-001…FL-005 · BR-001…BR-009 · NFR-001…NFR-004
review: reviews/app-spec-01.md — pass_with_notes
G1 prepared: gates/G1.md (pending) · next: human_decision — run /app-approve
```
**Product** · `/app-review` (tùy chọn): nhờ reviewer độc lập đọc lại phase hiện tại. Kết quả được ghi vào
`reviews/app-spec-02.md`. Nên chạy khi bạn chưa chắc trước lúc duyệt.

**Product** · `/app-approve` · **Bạn quyết định**: xem `gates/G1.md` và `02-spec/functional-spec.md` rồi trả
lời. Nếu từ chối, `/app-next` sẽ làm lại theo lý do bạn đưa ra.

### P3 · Design theo checkpoint (Figma Bridge) → G2
**Product** · `/app-next` (DC1) **[MÔ PHỎNG]**

Agent viết brand brief và `theme.json` (seed màu, font, treatment), chạy `dstokens check`, áp theme vào file
Figma `Mintly Notes – Design` (bản duplicate của master DS) và thiết kế 2–3 màn hình chủ chốt. Sau đó dừng
lại để bạn duyệt hướng visual.
```text
run_skill: app-design checkpoint DC1 (visual direction)
theme.json check: 0 DESIGN errors · Figma parity 201/201 · screens: S-001, S-004, S-007
design-progress.yaml: DC1 awaiting review · next: human_decision — run /app-approve
```
> **Bạn:** `/app-approve`, sau đó trả lời "accepted" hoặc "changes_requested: màu chủ đạo ấm hơn". Đổi hướng
> ở bước này chỉ phải sửa 3 màn hình, không phải 30.

**Product** · `/app-next` (DC2…n) **[MÔ PHỎNG]**

Mỗi lần thiết kế một flow (ví dụ FL-002 "Tạo ghi chú"), export PNG, cập nhật `design-map.yaml` rồi dừng để
bạn xem screenshot. Khi flow cuối được chấp nhận, design-reviewer kiểm tra toàn bộ và agent chuẩn bị G2.
```text
checkpoint DC3 (FL-002): 6 states designed · contrast ≥ 4.5:1 · targets ≥ 48dp
…
G2 prepared: gates/G2.md (pending) · next: human_decision — run /app-approve
```

### P4 · Plan và test design → G3
**Product** · `/app-next` × 2 **[MÔ PHỎNG]**

Lần 1, `/app-plan` viết `architecture.md` và `backlog.yaml` (T-001…). Lần 2, `/app-test-design` viết
`test-plan.yaml` (TC-### cho mọi F/FL/BR/NFR) rồi chuẩn bị G3. Kỳ vọng của test được chốt **trước** khi viết code.
```text
app-plan: backlog T-001…T-018 · DEC-004 Room (architecture) · review pass
app-test-design: TC-001…TC-047 (unit 28 · integration 9 · ui 7 · manual 3) · G3 prepared
```

### P5 · Implement từng task
**Product** · `/app-next` (lặp lại) **[MÔ PHỎNG]**

Task đầu tiên tạo `app/` từ Android starter (`init-android` với package, tên app và theme). Với mỗi task:
viết test cho TC trước (red) → viết code (green) → chạy test → commit → reviewer kiểm tra nhẹ → dừng.
```text
run_skill: app-implement task T-001 (bootstrap app/ + note list)
init-android: app/ created (com.mintly.notes, theme mintly-notes) · TC-001, TC-002 green
commit …  mintly-notes: P5 T-001 note list
next: run_skill app-implement task T-002        # … tới T-018, rồi full build + lint + review → P5 complete
```

### P6 · Verify với vòng tự sửa lỗi → G4
**Product** · `/app-next` (lặp lại) **[MÔ PHỎNG]**

Vòng lặp: chạy toàn bộ test → khi fail thì lưu evidence, mở `BUG-###` và làm RCA. Lỗi do implementation →
task chuyển sang `rework`, `/app-next` gọi `/app-implement` để sửa, rồi `/app-verify` chạy lại test (tối đa
3 vòng). Lỗi do spec hoặc test → tạo CR. Lỗi do môi trường → báo blocker. Sau cùng chạy regression toàn bộ,
viết equivalence report (app gốc ↔ app mới trên cùng thiết bị), kiểm tra offline (airplane mode, cần bạn
đồng ý), rồi chuẩn bị G4.
```text
RUN-001: 47 TC · 45 pass · 2 fail → BUG-001 (TC-031 sort order) RCA: implementation → T-009 rework
next: run_skill app-implement task T-009 (rework BUG-001)
… fix → RUN-002 targeted: TC-031 pass → BUG-001 verified
RUN-003 regression: 47/47 pass · equivalence: 26/26 in-scope F/FL/BR (24 equivalent, 2 intentionally different: DEC-006, CR-001)
G4 prepared: gates/G4.md (pending) · next: human_decision — run /app-approve
```

### P7 · Release → G5 → done
**Product** · `/app-next` **[MÔ PHỎNG]**

`/app-release` hỏi versionName, tạo release build có thể dựng lại từ tag, viết licenses (font OFL…),
release notes và store listing rồi chuẩn bị G5. Skill này không bao giờ push hay upload.
```text
release 1.0.0 (versionCode 1) · reproducible rebuild: identical · licenses: 14 entries
G5 prepared · /app-approve → recorded G5
/app-next → done: all phases approved
```

## 4. Các nhánh phụ
**Product** · `/app-change "Thêm sắp xếp theo màu nhãn"` **[MÔ PHỎNG]**

Dùng để sửa thứ đã được duyệt, ví dụ sau G1. Agent tạo `changes/CR-001.md` và dùng `factory trace` để ghi
impact: các ID F/BR/TC bị ảnh hưởng và những gate sẽ bị stale. Sau đó dừng lại chờ bạn duyệt. Nếu CR bị từ
chối thì không có gì thay đổi.
```text
CR-001 pending · affects F-004, BR-003, TC-012 · stale after apply: G1 (and downstream G2…)
next: human_decision — run /app-approve CR-001
/app-approve → approved · /app-next → apply_cr: spec.yaml v2 (cites CR-001) → G1 stale → re-prepare G1
```

**Factory** · `/factory-update ~/Documents/Collabs/products/mintly-notes` **[MÔ PHỎNG]**

Chạy dry-run: liệt kê file do factory quản lý sẽ đổi, phân loại tooling (áp dụng ngay) hay requirement
(template, rule, checklist), báo xung đột và báo phase nào nên "re-review recommended". Approval cũ không bao
giờ bị hủy tự động. Chỉ ghi vào product khi bạn đồng ý (`--apply`). Spec, design, test và lịch sử workflow
của product không bao giờ bị ghi đè.

**Factory** · `/factory-doctor` · `/factory-feedback` · `/factory-design-system`

`/factory-doctor` kiểm tra sức khỏe factory và product (chỉ đọc). `/factory-feedback` ghi góp ý thành
`FB-###`. `/factory-design-system 0.2 "…"` đổi Master DS: tạo review record pending, bạn duyệt xong mới
phân phối được sang các product.

## 5. Bảng tra nhanh: `/app-next` sẽ làm gì?
| `factory next` | Ý nghĩa | Bạn làm |
|---|---|---|
| `run_skill` | Có bước cần chạy: phase mới, batch discovery, checkpoint design, task P5, bước trong vòng lặp P6 | Không cần làm gì, agent tự chạy |
| `human_decision` | Có gate, CR hoặc checkpoint đang chờ | `/app-approve` |
| `apply_cr` | CR đã duyệt nhưng chưa áp dụng | `/app-next` (agent áp dụng) |
| `invalidate` | Thay đổi làm gate cũ bị stale | `/app-next` |
| `blocked` | Có câu hỏi mở, lỗi sau 3 vòng sửa, hoặc artifact đã duyệt bị sửa trái phép | Đọc blocker, trả lời hoặc quyết định |
| `done` | Mọi phase đã được duyệt | Hết việc |
