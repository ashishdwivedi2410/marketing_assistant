// Small building blocks used on every page.
import { AlertTriangle, CheckCircle2, Info, LoaderCircle } from "lucide-react";

export function PageHeader({ title, children, description }) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-2xl">
        <h1 className="condensed text-[30px]">{title}</h1>
        {description && <p className="mt-1 text-muted">{description}</p>}
      </div>
      {children && <div className="flex flex-wrap items-center gap-2">{children}</div>}
    </header>
  );
}

export function Section({ title, action, children, className = "" }) {
  return (
    <section className={`mb-8 ${className}`}>
      {(title || action) && (
        <div className="mb-3 flex items-baseline justify-between gap-4">
          {title && <h2 className="text-[19px]">{title}</h2>}
          {action}
        </div>
      )}
      {children}
    </section>
  );
}

export function Panel({ children, className = "" }) {
  return <div className={`rounded-lg border border-line bg-panel ${className}`}>{children}</div>;
}

const BUTTONS = {
  primary: "bg-text text-ink hover:bg-white",
  approve: "bg-t6 text-ink hover:brightness-110",
  secondary: "border border-line text-text hover:bg-raised",
  danger: "border border-danger/60 text-danger hover:bg-danger/10",
  quiet: "text-muted hover:text-text",
};

export function Button({ variant = "secondary", busy = false, className = "", children, ...props }) {
  return (
    <button
      type="button"
      disabled={busy || props.disabled}
      className={`inline-flex items-center justify-center gap-2 rounded-md px-3.5 py-2 text-[14px] font-semibold transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${BUTTONS[variant]} ${className}`}
      {...props}
    >
      {busy && <LoaderCircle aria-hidden className="size-4 motion-safe:animate-spin" />}
      {children}
    </button>
  );
}

const NOTICE = {
  error: { icon: AlertTriangle, style: "border-danger/50 text-danger" },
  info: { icon: Info, style: "border-line text-muted" },
  success: { icon: CheckCircle2, style: "border-t6/50 text-t6" },
};

export function Notice({ tone = "info", children, className = "" }) {
  const { icon: Icon, style } = NOTICE[tone];
  return (
    <div role={tone === "error" ? "alert" : "status"} className={`flex items-start gap-2.5 rounded-md border px-3.5 py-2.5 text-[14px] ${style} ${className}`}>
      <Icon aria-hidden className="mt-0.5 size-4 shrink-0" />
      <div className="min-w-0">{children}</div>
    </div>
  );
}

export function Loading({ label = "Loading" }) {
  return (
    <div className="flex items-center gap-2 py-8 text-muted" role="status">
      <LoaderCircle aria-hidden className="size-4 motion-safe:animate-spin" />
      {label}
    </div>
  );
}

export function Empty({ title, children }) {
  return (
    <div className="rounded-lg border border-dashed border-line px-5 py-8 text-center">
      <p className="font-semibold">{title}</p>
      {children && <div className="mx-auto mt-1 max-w-md text-[14px] text-muted">{children}</div>}
    </div>
  );
}

export function Field({ label, hint, children }) {
  return (
    <label className="flex flex-col gap-1.5 text-[14px]">
      <span className="font-semibold">{label}</span>
      {children}
      {hint && <span className="text-[13px] text-muted">{hint}</span>}
    </label>
  );
}
