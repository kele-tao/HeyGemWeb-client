# HeyGem Web 前端

> AI 数字人创作平台（商业版 v3）前端：React 18 + TypeScript 5 + Vite 5 + Tailwind CSS 3 + Zustand 4 + React Router 6 + i18next。
> 视觉体系、外壳结构与交互规则见 `ai-docs/前端设计/模块设计/设计_设计体系与应用外壳.md`（设计变量以 `src/index.css` 与 `tailwind.config.js` 为唯一事实源）。

## 开发

```bash
npm install
npm run dev      # http://localhost:8080，/api 代理到 127.0.0.1:8000
```

后端需先启动（见 `../backend/README.md`）：`HEYGEM_AI_MODE=mock python main.py`。

## 构建

```bash
npx tsc --noEmit     # 类型检查（0 error）
npm run build        # tsc -b && vite build，产物在 dist/
npm run preview      # 本地预览构建产物
```

产物 `dist/` 是纯静态文件，由 nginx 托管并同源反代 `/api`（`nginx.conf`）。

## 路由

| 路径 | 访问要求 | 页面 |
|------|----------|------|
| `/login` | 公开（已登录访问则跳工作台） | 登录 / 注册 |
| `/` | 登录态 | 工作台（统计、最近作品、快捷入口、近 7 天节奏） |
| `/works` | 登录态 | 作品库（筛选、播放、下载、分享、重试、删除） |
| `/avatars` | 登录态 | 数字人形象库 |
| `/voices` | 登录态 | 声音库（试听） |
| `/editor` | 登录态 + 至少一个数字人 | 四步创作编辑器 |
| `/s/:token` | 公开 | 分享落地页（单个作品播放 + 下载；链接失效有明确提示） |
| `/404`、`*` | — | 未找到 |

## 数据与认证

- 唯一 HTTP 调用层 `src/api/`：`client.ts` 负责令牌（内存 + `localStorage` 镜像）、401 单例刷新重放、上传进度、统一错误模型；
  `index.ts` 按资源封装（`avatars` / `voices` / `videos` / `share`）。
- 访问令牌 `Authorization: Bearer`；刷新令牌走 HttpOnly Cookie，前端不落存储。
- 全局状态：`useAppStore`（用户资源与统计）、`useProjectStore`（编辑器草稿，localStorage）、`useAuthStore`、`useThemeStore`。
- 进度轮询 `hooks/useVideoProgress.ts`：指数退避，全部终态即停。

## 目录结构

```
web/
├── public/               # favicon.svg / manifest.json / sw.js（PWA）
├── src/
│   ├── api/              # client.ts（统一请求）/ index.ts（资源封装）/ auth.ts / errors.ts
│   ├── components/
│   │   ├── brand/        # HeyGemLogo
│   │   ├── editor/       # 四步编辑器：StepAvatar / StepVoice / StepScript / StepReview / WizardSteps / PreviewPanel
│   │   ├── feedback/     # Modal / ConfirmDialog / EmptyState / Skeleton / Onboarding / SearchFilter / ErrorBoundary
│   │   ├── home/         # PageHeader / StatsRow / RecentWorks / QuickEntries / WeeklyPace / FirstRunEmpty
│   │   ├── layout/       # AppLayout / Topbar / SidebarParts / MobileDrawer / RequireAuth / RouteGuard / HelpMenu
│   │   ├── login/        # StudioVisual（纯 CSS/SVG 影棚构图）/ useLoginForm
│   │   ├── modals/       # 上传、试听、模板、失败诊断、播放器、账户设置
│   │   ├── ui/           # StatusBadge / RenameDialog
│   │   └── works/        # VideoCard / AvatarCard / VoiceCard
│   ├── hooks/            # useVideoProgress / useMediaMeta / useShortcuts / useConfirm / useDocumentTitle ...
│   ├── i18n/             # zh.ts / en.ts（键结构一致）
│   ├── lib/              # utils.ts / videoActions.ts / category.ts
│   ├── pages/            # HomePage / WorksPage / AvatarsPage / VoicesPage / EditorPage / LoginPage / SharePage
│   ├── store/            # useAppStore / useAuthStore / useProjectStore / useThemeStore
│   ├── types/            # 与后端契约对齐（snake_case）
│   ├── App.tsx / main.tsx / index.css
├── index.html / vite.config.ts / tailwind.config.js / tsconfig*.json / nginx.conf
```

## 约定

- 颜色只用语义 CSS 变量（`rgb(var(--surface))` 等），业务代码不写十六进制色值；状态色只用于徽标、图标与进度。
- 动效只表达状态反馈（≤240ms），禁止循环装饰动画；`prefers-reduced-motion: reduce` 时全部关闭。
- 键盘可达：全部交互元素可 Tab 到达，弹窗有焦点陷阱与 Esc 关闭，图标按钮必须有 `aria-label`（`../backend/scripts/e2e_smoke.py` 会校验）。
- 文案统一走 i18n（`zh.ts` / `en.ts` 键一一对应）。
- 不依赖任何外网 CDN 或远程字体，离线可用。
