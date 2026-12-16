import { ArrowDown, ArrowUp, ArrowUpDown } from "lucide-react";

interface SortHeaderButtonProps {
  label: string;
  field: string;
  activeField: string;
  order: "asc" | "desc";
  onSort: (field: string) => void;
}

export function SortHeaderButton({ label, field, activeField, order, onSort }: SortHeaderButtonProps) {
  const isActive = activeField === field;
  return (
    <button
      type="button"
      onClick={() => onSort(field)}
      className="inline-flex items-center gap-1 text-left font-semibold uppercase tracking-wider text-muted-foreground transition-colors hover:text-foreground"
    >
      <span>{label}</span>
      {isActive ? (
        order === "asc" ? (
          <ArrowUp className="h-3.5 w-3.5 text-primary" />
        ) : (
          <ArrowDown className="h-3.5 w-3.5 text-primary" />
        )
      ) : (
        <ArrowUpDown className="h-3 w-3 opacity-50" />
      )}
    </button>
  );
}
