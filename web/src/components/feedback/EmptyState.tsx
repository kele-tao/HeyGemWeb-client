import { ReactNode } from 'react'
import { cn } from '@/lib/utils'

interface EmptyStateProps {
  icon: ReactNode
  title: string
  description?: string
  action?: ReactNode
  /** 操作之外的补充引导（如上手步骤），居中显示在操作下方 */
  extra?: ReactNode
  className?: string
}

/** 空状态：静态表面，无渐变光晕 */
export default function EmptyState({
  icon,
  title,
  description,
  action,
  extra,
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center px-6 py-16 text-center',
        className,
      )}
    >
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-xl border border-[rgb(var(--hairline))] bg-[rgb(var(--surface-2))] text-[rgb(var(--text-2))]">
        {icon}
      </div>
      <h3 className="text-lg font-semibold text-[rgb(var(--text))] text-balance">{title}</h3>
      {description && (
        <p className="mt-1.5 max-w-md text-sm leading-relaxed text-[rgb(var(--text-3))] text-pretty">
          {description}
        </p>
      )}
      {action && <div className="mt-5">{action}</div>}
      {extra && <div className="mt-6 w-full">{extra}</div>}
    </div>
  )
}
