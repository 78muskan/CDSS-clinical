import { useId } from "react";

interface FieldProps {

  label: string;
  value: string;

  onChange: (value: string) => void;

  placeholder?: string;
  disabled?: boolean;

  type?: "text" | "number";

  min?: number;
  max?: number;
  step?: string;

  maxLength?: number;

  description?: string;

}


export function CaseField({

  label,
  value,
  onChange,
  placeholder,
  disabled,
  type = "text",
  min,
  max,
  step,
  maxLength,
  description

}: FieldProps) {

  const id = useId();

  return (

    <div>

      <label
        htmlFor={id}
        className="block text-xs font-semibold mb-2"
      >
        {label}
      </label>

      <input
        id={id}
        className="field text-sm"
        type={type}
        value={value}
        placeholder={placeholder}
        disabled={disabled}
        min={min}
        max={max}
        step={step}
        maxLength={maxLength}
        onChange={event =>
          onChange(event.target.value)
        }
      />

      {description && (

        <p className="muted text-[11px] mt-2">
          {description}
        </p>

      )}

    </div>

  );

}


export function CaseTextarea({

  label,
  value,
  onChange,
  placeholder,
  disabled,
  maxLength = 250,
  rows = 3

}: FieldProps & {
  rows?: number;
}) {

  const id = useId();

  return (

    <div>

      <label
        htmlFor={id}
        className="block text-xs font-semibold mb-2"
      >
        {label}
      </label>

      <textarea

        id={id}
        className="field text-sm resize-y"
        rows={rows}
        maxLength={maxLength}
        value={value}
        placeholder={placeholder}
        disabled={disabled}

        onChange={event =>
          onChange(event.target.value)
        }

      />

      <p className="muted text-[10px] text-right mt-1">
        {value.length}/{maxLength}
      </p>

    </div>

  );

}
