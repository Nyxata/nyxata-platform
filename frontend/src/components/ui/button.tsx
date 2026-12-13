import * as React from "react";
import { Slot } from "@radix-ui/react-slot";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center whitespace-nowrap rounded-lg text-sm font-medium transition-all duration-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-cyan-400 focus-visible:ring-offset-2 focus-visible:ring-offset-slate-950 disabled:pointer-events-none disabled:opacity-50 active:scale-[0.98]",
  {
    variants: {
      variant: {
        default:
          "bg-gradient-to-r from-cyan-500 to-blue-600 text-white font-semibold shadow-md shadow-cyan-950/40 hover:from-cyan-400 hover:to-blue-500 hover:shadow-cyan-500/25 border border-cyan-400/30",
        gradient:
          "bg-gradient-to-r from-cyan-500 to-blue-600 text-white font-semibold shadow-md shadow-cyan-950/40 hover:from-cyan-400 hover:to-blue-500 hover:shadow-cyan-500/25 border border-cyan-400/30",
        destructive:
          "bg-gradient-to-r from-rose-600 to-red-700 text-white shadow-md shadow-rose-950/40 hover:from-rose-500 hover:to-red-600 border border-rose-500/30",
        outline:
          "border border-slate-800 bg-slate-900/60 backdrop-blur-sm text-slate-200 hover:bg-slate-800/80 hover:text-white hover:border-slate-700",
        secondary:
          "bg-slate-800/80 text-slate-200 hover:bg-slate-700 hover:text-white border border-slate-700/50",
        ghost:
          "text-slate-400 hover:text-slate-100 hover:bg-slate-800/60",
        link:
          "text-cyan-400 underline-offset-4 hover:underline",
        cyber:
          "bg-cyan-500/10 text-cyan-300 border border-cyan-500/30 hover:bg-cyan-500/20 hover:border-cyan-400/60 shadow-glow-cyan/20",
      },
      size: {
        default: "h-9 px-4 py-2",
        sm: "h-8 rounded-md px-3 text-xs",
        lg: "h-11 rounded-lg px-6 text-base font-semibold",
        icon: "h-9 w-9",
      },
    },
    defaultVariants: {
      variant: "default",
      size: "default",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {
  asChild?: boolean;
}

const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, asChild = false, ...props }, ref) => {
    const Comp = asChild ? Slot : "button";
    return (
      <Comp
        className={cn(buttonVariants({ variant, size, className }))}
        ref={ref}
        {...props}
      />
    );
  }
);
Button.displayName = "Button";

export { Button, buttonVariants };
