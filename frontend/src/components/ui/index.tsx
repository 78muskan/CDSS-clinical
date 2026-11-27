import type {
  ReactNode,
  ButtonHTMLAttributes
} from "react";

import {
  AlertCircle,
  Inbox,
  RefreshCw,
  LoaderCircle
} from "lucide-react";

import { motion } from "motion/react";

export function Card({
  children,
  className = ""
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <motion.section
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.2 }}
      className={`surface ${className}`}
    >
      {children}
    </motion.section>
  );
}

export function Button({
  children,
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "danger";
}) {
  return (
    <button
      className={`button button-${variant} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}

export function EmptyState({
  title,
  description
}: {
  title: string;
  description: string;
}) {
  return (
    <div className="empty-state">
      <div className="empty-icon">
        <Inbox size={26} />
      </div>
      <h3 className="font-semibold">{title}</h3>
      <p className="muted text-sm mt-2">
        {description}
      </p>
    </div>
  );
}

export function ErrorState({
  message,
  retry
}: {
  message: string;
  retry?: () => void;
}) {
  return (
    <div role="alert" className="error-state">
      <AlertCircle size={20} />
      <div className="flex-1">
        <p className="font-medium">{message}</p>

        {retry && (
          <Button
            variant="secondary"
            className="mt-3"
            onClick={retry}
          >
            <RefreshCw size={14} />
            Retry
          </Button>
        )}
      </div>
    </div>
  );
}

export function LoadingState({
  message = "Loading workspace..."
}: {
  message?: string;
}) {
  return (
    <div role="status" className="space-y-4 p-6">
      <div className="flex items-center gap-3 muted text-sm">
        <LoaderCircle
          size={18}
          className="animate-spin"
        />
        {message}
      </div>
      {[100, 80, 92, 55].map((width, i) => (
        <div
          key={i}
          className="skeleton"
          style={{ width: `${width}%` }}
        />
      ))}
    </div>
  );
}

export function PageHeading({
  title,
  description,
  action
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-wrap justify-between gap-4 mb-6">
      <div>
        <h1 className="text-2xl md:text-3xl font-bold tracking-tight">
          {title}
        </h1>
        <p className="muted mt-2 text-sm">
          {description}
        </p>
      </div>
      {action}
    </div>
  );
}
