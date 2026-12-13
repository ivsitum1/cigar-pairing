/**
 * CLI for Python scrapers — same rules as `verifiedProductUrl` in the PWA.
 * Usage: npx tsx scripts/drink_url_match_cli.ts "<drink name>" "<url>"
 * Batch: npx tsx scripts/drink_url_match_cli.ts --batch < pairs.jsonl
 * Prints JSON: { "product": bool, "verified": bool } or batch array.
 */
import { readFileSync } from "node:fs";
import { isDrinkProductUrl, urlMatchesDrinkName } from "../src/lib/drinkBuyLink";

function check(name: string, url: string) {
  const product = isDrinkProductUrl(url);
  const verified =
    name && name !== "-" ? product && urlMatchesDrinkName(name, url) : false;
  return { product, verified };
}

if (process.argv[2] === "--batch") {
  const path = process.argv[3];
  const lines = (path ? readFileSync(path, "utf8") : readFileSync(0, "utf8"))
    .split(/\n/)
    .filter((l) => l.trim());
  const out = lines.map((line) => {
    const row = JSON.parse(line) as { name: string; url: string; key?: string };
    return { key: row.key, ...check(row.name, row.url) };
  });
  process.stdout.write(JSON.stringify(out));
} else {
  const name = process.argv[2] ?? "";
  const url = process.argv[3] ?? "";
  process.stdout.write(JSON.stringify(check(name, url)));
}