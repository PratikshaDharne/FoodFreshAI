#!/usr/bin/env bash
# Only needed after adding NEW Tailwind classes. Requires Node.js.
set -e
cd "$(dirname "$0")/../frontend/styles"
npm install --no-save tailwindcss@4 @tailwindcss/cli@4
npx @tailwindcss/cli -i input.css -o tailwind.css --minify
rm -rf node_modules package.json package-lock.json
