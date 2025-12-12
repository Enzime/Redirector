# Redirector Tools

This directory contains utilities for extending Redirector functionality.

## Kagi Bangs Converter

The `kagi-bangs-converter.py` script converts [Kagi bangs](https://github.com/kagisearch/bangs) to Redirector-compatible redirect rules, allowing you to use bang shortcuts directly from any search engine without needing Kagi.

### What are Bangs?

Bangs are shortcuts that redirect your search to specific websites. For example:
- `!w python` → Search Wikipedia for "python"
- `!yt cat videos` → Search YouTube for "cat videos"
- `!gh react` → Search GitHub for "react"
- `!so javascript async` → Search Stack Overflow for "javascript async"

### Quick Start

```bash
# Generate rules for popular bangs (recommended)
python3 kagi-bangs-converter.py --popular --output popular-bangs.json

# Then import popular-bangs.json into Redirector via Settings > Import
```

### Usage

```bash
python3 kagi-bangs-converter.py [options]
```

### Options

| Option | Description |
|--------|-------------|
| `--output FILE` | Output JSON file (default: kagi-bangs-redirector.json) |
| `--popular` | Only include popular/common bangs (~100 most useful) |
| `--triggers t1,t2,...` | Only include specific bang triggers |
| `--include-aliases` | Include bang aliases as separate rules |
| `--category CATEGORY` | Only include bangs from specific category |
| `--engines ENGINE...` | Search engines to create rules for (default: google) |
| `--all-engines` | Create rules for all supported search engines |
| `--limit N` | Limit to first N bangs |
| `--list-categories` | List all available categories and exit |
| `--list-popular` | List popular bang triggers and exit |
| `--local-bangs FILE` | Use a local bangs.json file instead of fetching |
| `--dry-run` | Show stats without writing file |

### Examples

```bash
# Popular bangs only (recommended for most users)
python3 kagi-bangs-converter.py --popular --output popular-bangs.json

# All bangs (warning: generates ~22,000 rules)
python3 kagi-bangs-converter.py --output all-bangs.json

# Specific bangs only
python3 kagi-bangs-converter.py --triggers g,w,yt,gh,so,mdn,npm --output dev-bangs.json

# Include all aliases for selected bangs
python3 kagi-bangs-converter.py --triggers wikipedia --include-aliases --output wiki-bangs.json

# Tech category only
python3 kagi-bangs-converter.py --category Tech --output tech-bangs.json

# Multiple search engines
python3 kagi-bangs-converter.py --popular --engines google duckduckgo bing --output multi-engine-bangs.json

# All supported search engines
python3 kagi-bangs-converter.py --popular --all-engines --output all-engines-bangs.json

# List available categories
python3 kagi-bangs-converter.py --list-categories

# List popular bangs
python3 kagi-bangs-converter.py --list-popular

# Dry run to see stats
python3 kagi-bangs-converter.py --popular --dry-run
```

### Supported Search Engines

The converter can create rules for these search engines:

- Google (default)
- DuckDuckGo
- Bing
- Brave Search
- Ecosia
- Startpage
- Qwant

### How It Works

The converter creates Redirector rules that:

1. Match search URLs containing bang patterns (e.g., `?q=!yt+cat+videos`)
2. Extract the search query after the bang
3. Redirect to the target website with the query

Bangs can be placed at the start or end of your search:
- `!yt cat videos` (bang at start)
- `cat videos !yt` (bang at end)

### Importing into Redirector

1. Generate the JSON file using the converter
2. Open Redirector settings (click extension icon > Edit Redirects)
3. Click "Import" at the bottom of the page
4. Select the generated JSON file
5. Done! Your bangs are now active

### Performance Considerations

- **Popular bangs** (~100 bangs, ~200 rules) - Recommended for most users
- **All bangs** (~11,000 bangs, ~22,000 rules) - May impact browser performance

The `--popular` flag includes commonly used bangs across categories:
- Search engines (Google, Bing, DuckDuckGo, etc.)
- Reference (Wikipedia, Wiktionary, Urban Dictionary)
- Development (GitHub, Stack Overflow, MDN, npm, PyPI)
- Social media (Twitter/X, Reddit, YouTube, etc.)
- Shopping (Amazon, eBay, etc.)
- And more...

### Updating Bangs

Kagi bangs are community-maintained and updated regularly. To update your redirects:

1. Run the converter again with the same options
2. Import the new JSON file into Redirector
3. Redirector will skip duplicate rules automatically

### Troubleshooting

**Bang not working?**
- Make sure the bang is included in your generated rules
- Check that Redirector is enabled
- Try clearing your browser cache
- Ensure the rule is not disabled in Redirector

**Too many redirects / browser is slow?**
- Use `--popular` instead of generating all bangs
- Use `--triggers` to only include bangs you actually use

**Bang not found in popular list?**
- Use `--triggers BANGNAME` to add specific bangs
- Or generate all bangs with the default options

### Contributing

The Kagi bangs database is community-maintained at https://github.com/kagisearch/bangs. You can contribute new bangs or improvements there.
