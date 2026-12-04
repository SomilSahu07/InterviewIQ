import { defineConfig, globalIgnores } from "eslint/config";
import core from "eslint-config-next/core-web-vitals";
export default defineConfig([
  ...core,
  globalIgnores([".next/**", "next-env.d.ts"]),
]);
