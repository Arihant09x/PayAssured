import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "sans-serif"],
      },
      colors: {
        border: "var(--border)",
        input: "var(--border)",
        ring: "var(--primary)",
        background: "var(--background)",
        foreground: "var(--text-primary)",
        sidebar: "var(--sidebar)",
        primary: {
          DEFAULT: "var(--primary)",
          foreground: "var(--primary-foreground)",
        },
        success: "var(--success)",
        warning: "var(--warning)",
        danger: "var(--danger)",
        destructive: {
          DEFAULT: "var(--danger)",
          foreground: "#FFFFFF",
        },
        secondary: {
          DEFAULT: "var(--muted)",
          foreground: "var(--text-primary)",
        },
        muted: {
          DEFAULT: "var(--muted)",
          foreground: "var(--text-secondary)",
        },
        accent: {
          DEFAULT: "var(--muted)",
          foreground: "var(--text-primary)",
        },
        card: {
          DEFAULT: "var(--card)",
          foreground: "var(--text-primary)",
        },
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
      },
    },
  },
  plugins: [require("tailwindcss-animate")],
};

export default config;
