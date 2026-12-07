"use client";
import { useId, useState, type InputHTMLAttributes } from "react";

export default function PasswordField({
  label,
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { label: string }) {
  const id = useId();
  const [visible, setVisible] = useState(false);
  return (
    <div style={{ display: "grid", gap: 6 }}>
      <label htmlFor={id}>{label}</label>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "minmax(0,1fr) auto",
          gap: 6,
        }}
      >
        <input {...props} id={id} type={visible ? "text" : "password"} />
        <button
          type="button"
          aria-controls={id}
          aria-label={(visible ? "Hide " : "Show ") + label.toLowerCase()}
          style={{
            minWidth: 64,
            minHeight: 44,
            padding: "0 10px",
            background: "#efeff9",
            color: "#393475",
            borderRadius: 8,
          }}
          onClick={() => setVisible((v) => !v)}
        >
          {visible ? "Hide" : "Show"}
        </button>
      </div>
    </div>
  );
}
