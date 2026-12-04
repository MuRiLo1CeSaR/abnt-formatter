import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#fafaf9",
        ink: "#1c1917",
        accent: "#b45309",
      },
    },
  },
  plugins: [],
};
export default config;
