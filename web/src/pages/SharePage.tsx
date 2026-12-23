import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import {
  AlertCircle,
  Clock,
  Download,
  Link2Off,
  Moon,
  Sparkles,
  Sun,
} from 'lucide-react'
import { api } from '@/api'
import { ApiError } from '@/api/client'
import HeyGemLogo from '@/components/brand/HeyGemLogo'
import { Skeleton } from '@/components/feedback/Skeleton'
import { useThemeStore } from '@/store/useThemeStore'
import { formatDateTime, formatDuration } from '@/lib/utils'
import type { ShareMeta } from '@/types'

type Status = 'loading' | 'ready' | 'invalid' | 'error'

/**
 * 公开分享落地页（/s/:token）
 * - 免登录：只读取单个作品的元信息（/api/share/{token}/meta）与视频流（/api/share/{token}）
 * - 不暴露作者、列表与其他资源；链接失效（撤销/删除）时给出明确提示而非空白页
 * - 视觉沿用设计体系：预览即主角、无装饰动画、结构色分层
 */
export default function SharePage() {
  const { t } = useTranslation()
  const { token = '' } = useParams()
  const { theme, toggle } = useThemeStore()
  const [meta, setMeta] = useState<ShareMeta | null>(null)
  const [status, setStatus] = useState<Status>('loading')
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    let alive = true
    setStatus('loading')
    api.share
      .meta(token)
      .then((data) => {
        if (!alive) return
        setMeta(data)
        setStatus('ready')
      })
      .catch((err: unknown) => {
        if (!alive) return
        const notFound =
          err instanceof ApiError && (err.status === 404 || err.code === 'SHARE_NOT_FOUND')
        setStatus(notFound ? 'invalid' : 'error')
      })
    return () => {
      alive = false
    }
  }, [token, attempt])

  useEffect(() => {
    const title = meta ? t('share.pageTitle', { title: meta.title || t('share.untitled') }) : 'HeyGem'
    document.title = title
    return () => {
      document.title = 'HeyGem'
    }
  }, [meta, t])

  const streamUrl = api.share.streamUrl(token)

  return (
    <div className="flex min-h-full flex-col bg-[rgb(var(--bg))]">
      <header className="mx-auto flex h-16 w-full max-w-[960px] flex-shrink-0 items-center justify-between px-4 sm:px-6">
        <Link to="/login" className="flex items-center" aria-label="HeyGem">
          <HeyGemLogo size={28} />
        </Link>
        <button
          type="button"
          onClick={toggle}
          className="btn btn-ghost btn-icon btn-sm"
          aria-label={t('layout.theme')}
          title={t('layout.theme')}
        >
          {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
        </button>
      </header>

      <main className="mx-auto w-full max-w-[960px] flex-1 px-4 pb-12 sm:px-6">
        {status === 'loading' && (
          <div className="card overflow-hidden" aria-busy="true" aria-live="polite">
            <Skeleton className="aspect-video w-full rounded-none" />
            <div className="space-y-2 p-5">
              <Skeleton className="h-3 w-20" />
              <Skeleton className="h-6 w-2/3" />
              <Skeleton className="h-3 w-1/3" />
            </div>
            <span className="sr-only">{t('share.loading')}</span>
          </div>
        )}

        {status === 'ready' && meta && (
          <>
            <article className="card overflow-hidden">
              <div className="preview-frame aspect-video rounded-none">
                <video
                  src={streamUrl}
                  controls
                  playsInline
                  preload="metadata"
                  aria-label={meta.title || t('share.untitled')}
                  className="h-full w-full bg-[rgb(var(--preview))] object-contain"
                />
              </div>

              <div className="flex flex-col gap-4 p-5 sm:flex-row sm:items-end sm:justify-between sm:p-6">
                <div className="min-w-0">
                  <div className="text-[11px] font-medium uppercase tracking-[0.08em] text-[rgb(var(--text-3))]">
                    {t('layout.studio')}
                  </div>
                  <h1 className="mt-1 break-words text-2xl font-semibold tracking-[-0.02em] text-[rgb(var(--text))]">
                    {meta.title || t('share.untitled')}
                  </h1>
                  <div className="num mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-[rgb(var(--text-3))]">
                    {meta.duration_ms != null && (
                      <span className="flex items-center gap-1">
                        <Clock className="h-3 w-3" aria-hidden />
                        {t('share.duration')} {formatDuration(meta.duration_ms)}
                      </span>
                    )}
                    <span>
                      {t('share.publishedAt')} {formatDateTime(meta.created_at)}
                    </span>
                  </div>
                </div>

                <a
                  href={streamUrl}
                  download={`${meta.title || 'heygem'}.mp4`}
                  className="btn-primary flex-shrink-0"
                >
                  <Download className="h-4 w-4" aria-hidden />
                  {t('share.download')}
                </a>
              </div>
            </article>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[rgb(var(--hairline))] bg-[rgb(var(--surface-2))] px-4 py-3">
              <div className="flex min-w-0 items-center gap-2 text-xs text-[rgb(var(--text-2))]">
                <Sparkles className="h-3.5 w-3.5 flex-shrink-0 text-[rgb(var(--accent))]" aria-hidden />
                <span className="truncate">{t('share.footer')}</span>
              </div>
              <Link to="/login" className="btn-secondary btn-sm flex-shrink-0">
                {t('share.createOwn')}
              </Link>
            </div>
          </>
        )}

        {status === 'invalid' && (
          <div className="card flex flex-col items-center px-6 py-16 text-center">
            <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-xl border border-[rgb(var(--hairline))] bg-[rgb(var(--surface-2))] text-[rgb(var(--text-2))]">
              <Link2Off className="h-6 w-6" aria-hidden />
            </div>
            <h1 className="text-lg font-semibold text-[rgb(var(--text))]">
              {t('share.invalidTitle')}
            </h1>
            <p className="mt-1.5 max-w-md text-sm leading-relaxed text-[rgb(var(--text-3))]">
              {t('share.invalidDesc')}
            </p>
            <Link to="/login" className="btn-primary mt-5">
              {t('share.goHome')}
            </Link>
          </div>
        )}

        {status === 'error' && (
          <div className="card flex flex-col items-center px-6 py-16 text-center" role="alert">
            <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-xl border border-[rgb(var(--danger))]/25 bg-[rgb(var(--danger))]/10 text-[rgb(var(--danger))]">
              <AlertCircle className="h-6 w-6" aria-hidden />
            </div>
            <h1 className="text-lg font-semibold text-[rgb(var(--text))]">
              {t('share.loadFailTitle')}
            </h1>
            <p className="mt-1.5 max-w-md text-sm leading-relaxed text-[rgb(var(--text-3))]">
              {t('share.loadFailDesc')}
            </p>
            <button
              type="button"
              onClick={() => setAttempt((n) => n + 1)}
              className="btn-primary mt-5"
            >
              {t('share.retry')}
            </button>
          </div>
        )}
      </main>
    </div>
  )
}
