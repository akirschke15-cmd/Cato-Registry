import { createContext, useContext, useState, type ReactNode } from "react";

type PushToast = (msg: string) => void;

const ToastCtx = createContext<PushToast>(() => {});

interface ToastItem {
  id: string;
  msg: string;
}

export function ToastHost({ children }: { children: ReactNode }) {
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const push: PushToast = (msg) => {
    const id = Math.random().toString(36).slice(2);
    setToasts((t) => [...t, { id, msg }]);
    setTimeout(() => setToasts((t) => t.filter((x) => x.id !== id)), 2400);
  };
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toast-region">
        {toasts.map((t) => (
          <div className="toast" key={t.id}>
            <span className="check">✓</span> {t.msg}
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}

export function useToast(): PushToast {
  return useContext(ToastCtx);
}
