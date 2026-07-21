import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-md text-sm font-medium transition-all focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[var(--accent)] disabled:pointer-events-none disabled:opacity-50 cursor-pointer",
  {
    variants: {
      variant: {
        default:
          "bg-[var(--accent)] text-black hover:brightness-110 shadow-[0_0_20px_rgba(34,211,238,0.25)]",
        secondary:
          "bg-[var(--panel-2)] text-[var(--foreground)] border border-[var(--border)] hover:border-[var(--accent)]",
        danger:
          "bg-[var(--loss)]/20 text-[var(--loss)] border border-[var(--loss)]/40 hover:bg-[var(--loss)]/30",
        ghost: "hover:bg-white/5 text-[var(--foreground)]",
        outline:
          "border border-[var(--accent)]/50 text-[var(--accent)] hover:bg-[var(--accent)]/10",
        profit:
          "bg-[var(--profit)] text-black hover:brightness-110 shadow-[0_0_20px_rgba(74,222,128,0.25)]",
      },
      size: {
        default: "h-10 px-4 py-2",
        sm: "h-8 rounded-md px-3 text-xs",
        lg: "h-12 rounded-lg px-8 text-base",
        xl: "h-14 rounded-xl px-10 text-lg font-semibold tracking-wide",
        icon: "h-10 w-10",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  },
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button
      className={cn(buttonVariants({ variant, size, className }))}
      ref={ref}
      {...props}
    />
  ),
);
Button.displayName = "Button";
