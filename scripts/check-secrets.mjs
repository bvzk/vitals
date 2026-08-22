import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";

const files = execFileSync("git", ["ls-files", "-z", "--cached", "--others", "--exclude-standard"], { encoding: "utf8" }).split("\0").filter(Boolean);
const findings = [];
const rules = [
  ["private key", /-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----/],
  ["GitHub token", /\b(?:ghp|github_pat)_[A-Za-z0-9_]{20,}\b/],
  ["AWS access key", /\bAKIA[0-9A-Z]{16}\b/],
  ["assigned secret", /(?:CLIENT_SECRET|CONSUMER_SECRET|PASSWORD|ENCRYPTION_KEY|API_KEY|ACCESS_TOKEN)[ \t]*=[ \t]*[^\s#]{12,}/]
];

for (const file of files) {
  if (file === "scripts/check-secrets.mjs") continue;
  if (/\.(?:png|jpe?g|gif|webp|woff2?|pdf|lock)$/i.test(file) || file === "package-lock.json") continue;
  let content;
  try { content = readFileSync(file, "utf8"); } catch { continue; }
  for (const [name, pattern] of rules) {
    if (pattern.test(content)) findings.push(`${file}: possible ${name}`);
  }
}

if (findings.length) {
  console.error("Potential secrets detected:\n" + findings.join("\n"));
  process.exit(1);
}
console.log(`Secret scan passed (${files.length} tracked files).`);
