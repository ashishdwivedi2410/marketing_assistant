import { STATUS } from "../services/format.js";

const TONES = {
  muted: "border-line text-muted",
  active: "border-t5/50 text-t5",
  attention: "border-t2/60 text-t2",
  good: "border-t6/50 text-t6",
  bad: "border-danger/60 text-danger",
};

export default function StatusBadge({ status }) {
  const { label, tone } = STATUS[status] || { label: status, tone: "muted" };
  return (
    <span className={`inline-flex shrink-0 items-center rounded-full border px-2 py-0.5 text-[12px] whitespace-nowrap ${TONES[tone]}`}>
      {label}
    </span>
  );
}
