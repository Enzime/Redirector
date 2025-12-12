#!/usr/bin/env python3
"""
Kagi Bangs to Redirector Converter

This script fetches the Kagi bangs database and converts them to
Redirector-compatible redirect rules. Users can then use bangs like
!g, !w, !yt directly from any search engine.

Usage:
    python3 kagi-bangs-converter.py [options]

Options:
    --output FILE          Output JSON file (default: kagi-bangs-redirector.json)
    --bangs-url URL        URL to fetch bangs.json from
    --local-bangs FILE     Use a local bangs.json file instead of fetching
    --engines ENGINE       Search engines to create rules for (default: google)
    --all-engines          Create rules for all supported search engines
    --include-aliases      Include bang aliases (ts field) as separate rules
    --category CATEGORY    Only include bangs from specific category
    --list-categories      List all available categories and exit
    --popular              Only include popular/common bangs (~100 most useful)
    --limit N              Limit to first N bangs (alphabetically by trigger)
    --triggers t1,t2,...   Only include specific bang triggers
    --dry-run              Show stats without writing file

Examples:
    # Generate redirects with popular bangs only (recommended for most users)
    python3 kagi-bangs-converter.py --popular --output popular-bangs.json

    # Generate all bangs for Google search
    python3 kagi-bangs-converter.py --output all-bangs.json

    # Generate for multiple search engines
    python3 kagi-bangs-converter.py --engines google duckduckgo bing --output multi-engine.json

    # Only specific triggers
    python3 kagi-bangs-converter.py --triggers g,w,yt,gh,so --output essential-bangs.json
"""

import json
import re
import sys
import argparse
import urllib.request
import urllib.error
from datetime import datetime
from typing import Optional

# Default Kagi bangs URL
DEFAULT_BANGS_URL = "https://raw.githubusercontent.com/kagisearch/bangs/main/data/bangs.json"

# Popular/commonly used bang triggers (curated list)
POPULAR_BANGS = {
    # Search engines
    'g', 'google', 'b', 'bing', 'ddg', 'sp', 'startpage', 'brave', 'eco', 'ecosia',
    'ya', 'yandex', 'qw', 'qwant',
    # Reference
    'w', 'wikipedia', 'wiki', 'wikt', 'wiktionary', 'ud', 'urbandict',
    # Development
    'gh', 'github', 'gl', 'gitlab', 'so', 'stackoverflow', 'mdn', 'npm', 'pypi',
    'crates', 'rubygems', 'packagist', 'nuget', 'maven', 'cocoapods',
    'docker', 'dockerhub', 'go', 'gopkg', 'hex',
    # Documentation
    'py', 'python', 'rust', 'rustdoc', 'js', 'php', 'java', 'cpp', 'c',
    'ruby', 'swift', 'kotlin', 'scala', 'haskell', 'elixir',
    # Social
    'tw', 'twitter', 'x', 'r', 'reddit', 'fb', 'facebook', 'ig', 'instagram',
    'li', 'linkedin', 'tiktok', 'mastodon', 'threads', 'hn', 'hackernews',
    # Video
    'yt', 'youtube', 'twitch', 'vimeo', 'v', 'dailymotion',
    # Maps & Travel
    'gm', 'gmaps', 'maps', 'osm', 'openstreetmap', 'flights', 'hotels',
    'booking', 'airbnb', 'tripadvisor',
    # Shopping
    'a', 'amazon', 'ebay', 'etsy', 'aliexpress', 'newegg', 'bestbuy',
    'walmart', 'target',
    # News
    'gn', 'news', 'bbc', 'cnn', 'nyt', 'wapo', 'guardian', 'reuters', 'ap',
    # Entertainment
    'imdb', 'rt', 'rottentomatoes', 'metacritic', 'tvdb', 'tmdb', 'mal',
    'spotify', 'soundcloud', 'bandcamp', 'genius', 'lyrics',
    # Knowledge & Learning
    'wolf', 'wolfram', 'wa', 'wolframalpha', 'quora', 'scholar', 'arxiv',
    'doi', 'pubmed', 'coursera', 'udemy', 'khanacademy',
    # Translation
    'tr', 'translate', 'gt', 'deepl', 'linguee',
    # Finance
    'yahoo', 'yf', 'yahoofin', 'gfin', 'coinbase', 'cmc', 'coinmarketcap',
    # Utilities
    'ip', 'whois', 'dns', 'ssl', 'archive', 'wayback', 'web', 'cache',
    'pdf', 'img', 'images', 'gi', 'googleimages',
    # AI
    'chatgpt', 'openai', 'claude', 'anthropic', 'bard', 'perplexity', 'pplx',
}

# Supported search engine patterns
# Format: (name, url_pattern_regex, query_param)
SEARCH_ENGINES = {
    "google": {
        "name": "Google",
        "pattern": r"^https?://(www\.)?google\.[a-z.]+/search\?",
        "query_param": "q"
    },
    "duckduckgo": {
        "name": "DuckDuckGo",
        "pattern": r"^https?://(www\.)?duckduckgo\.com/?\?",
        "query_param": "q"
    },
    "bing": {
        "name": "Bing",
        "pattern": r"^https?://(www\.)?bing\.com/search\?",
        "query_param": "q"
    },
    "ecosia": {
        "name": "Ecosia",
        "pattern": r"^https?://(www\.)?ecosia\.org/search\?",
        "query_param": "q"
    },
    "startpage": {
        "name": "Startpage",
        "pattern": r"^https?://(www\.)?startpage\.com/sp/search\?",
        "query_param": "query"
    },
    "brave": {
        "name": "Brave Search",
        "pattern": r"^https?://search\.brave\.com/search\?",
        "query_param": "q"
    },
    "qwant": {
        "name": "Qwant",
        "pattern": r"^https?://(www\.)?qwant\.com/\?",
        "query_param": "q"
    }
}


def fetch_bangs(url: str) -> list:
    """Fetch bangs from the given URL."""
    print(f"Fetching bangs from {url}...")
    try:
        with urllib.request.urlopen(url, timeout=30) as response:
            data = json.loads(response.read().decode('utf-8'))
            print(f"Fetched {len(data)} bangs")
            return data
    except urllib.error.URLError as e:
        print(f"Error fetching bangs: {e}")
        sys.exit(1)


def load_local_bangs(filepath: str) -> list:
    """Load bangs from a local file."""
    print(f"Loading bangs from {filepath}...")
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            print(f"Loaded {len(data)} bangs")
            return data
    except (IOError, json.JSONDecodeError) as e:
        print(f"Error loading bangs: {e}")
        sys.exit(1)


def escape_regex(s: str) -> str:
    """Escape special regex characters."""
    return re.sub(r'([.^$*+?{}\\[\]|()])', r'\\\1', s)


def convert_bang_url(url_template: str) -> str:
    """Convert Kagi bang URL template to Redirector format.

    Kagi uses {{{s}}} as placeholder, Redirector uses $1, $2, etc.
    """
    # Replace {{{s}}} with $1 (the captured search query)
    return url_template.replace("{{{s}}}", "$1")


def create_redirect_rule(bang: dict, trigger: str, engines: list) -> list:
    """Create Redirector rules for a single bang trigger.

    Returns a list of redirect rules (one per search engine pattern).
    """
    rules = []

    site_name = bang.get('s', 'Unknown')
    domain = bang.get('d', '')
    url_template = bang.get('u', '')
    category = bang.get('c', '')
    subcategory = bang.get('sc', '')

    if not url_template:
        return rules

    redirect_url = convert_bang_url(url_template)

    # Escape the trigger for regex
    escaped_trigger = escape_regex(trigger)

    for engine_key in engines:
        engine = SEARCH_ENGINES.get(engine_key)
        if not engine:
            continue

        engine_name = engine['name']
        param = engine['query_param']

        # Create patterns for both bang positions:
        # 1. Bang at start: ?q=!bang+search+terms or ?q=!bang%20search%20terms
        # 2. Bang at end: ?q=search+terms+!bang or ?q=search%20terms%20!bang

        # Pattern for bang at START of query
        # Matches: ?q=!bang+rest or ?q=!bang%20rest or &q=!bang+rest
        # The query can use + or %20 for spaces
        include_pattern_start = (
            f"^(https?://[^?]+\\?(?:[^#]*&)?{param}=)"  # URL up to query param
            f"(?:%21|!){escaped_trigger}"               # !bang (encoded or not)
            f"(?:[+%]20|%2B|\\+)"                       # space/+ separator
            f"([^&#]+)"                                  # search query (capture)
            f"(.*)$"                                     # rest of URL
        )

        # Pattern for bang at END of query
        include_pattern_end = (
            f"^(https?://[^?]+\\?(?:[^#]*&)?{param}=)"  # URL up to query param
            f"([^&#]+?)"                                 # search query (capture)
            f"(?:[+%]20|%2B|\\+)"                       # space/+ separator
            f"(?:%21|!){escaped_trigger}"               # !bang
            f"(&[^#]*|#.*)?$"                           # rest of URL (optional)
        )

        # Create description
        cat_info = f" [{category}" + (f"/{subcategory}]" if subcategory else "]") if category else ""

        # Rule for bang at start
        rules.append({
            "description": f"!{trigger} → {site_name}{cat_info}",
            "exampleUrl": f"https://www.google.com/search?q=!{trigger}+test+query",
            "exampleResult": redirect_url.replace("$1", "test+query"),
            "error": None,
            "includePattern": include_pattern_start,
            "excludePattern": "",
            "patternDesc": f"Redirects !{trigger} searches from {engine_name} to {domain}",
            "redirectUrl": redirect_url.replace("$1", "$2"),
            "patternType": "R",
            "processMatches": "urlDecode",
            "disabled": False,
            "grouped": False,
            "appliesTo": ["main_frame"]
        })

        # Rule for bang at end
        rules.append({
            "description": f"{site_name} !{trigger} (end){cat_info}",
            "exampleUrl": f"https://www.google.com/search?q=test+query+!{trigger}",
            "exampleResult": redirect_url.replace("$1", "test+query"),
            "error": None,
            "includePattern": include_pattern_end,
            "excludePattern": "",
            "patternDesc": f"Redirects searches ending with !{trigger} from {engine_name} to {domain}",
            "redirectUrl": redirect_url.replace("$1", "$2"),
            "patternType": "R",
            "processMatches": "urlDecode",
            "disabled": False,
            "grouped": False,
            "appliesTo": ["main_frame"]
        })

    return rules


def get_all_categories(bangs: list) -> set:
    """Extract all unique categories from bangs."""
    categories = set()
    for bang in bangs:
        if 'c' in bang:
            categories.add(bang['c'])
    return categories


def convert_bangs(bangs: list, engines: list, include_aliases: bool = False,
                  category_filter: Optional[str] = None,
                  popular_only: bool = False,
                  limit: Optional[int] = None,
                  specific_triggers: Optional[set] = None) -> list:
    """Convert all bangs to Redirector format."""
    redirects = []
    processed = 0
    skipped = 0

    # Sort bangs by trigger for consistent output
    sorted_bangs = sorted(bangs, key=lambda x: x.get('t', '').lower())

    # Apply limit if specified
    if limit and not specific_triggers and not popular_only:
        sorted_bangs = sorted_bangs[:limit]

    for bang in sorted_bangs:
        trigger = bang.get('t', '')
        if not trigger:
            skipped += 1
            continue

        # Filter by specific triggers if specified
        if specific_triggers and trigger.lower() not in specific_triggers:
            skipped += 1
            continue

        # Filter by popular bangs if specified
        if popular_only and trigger.lower() not in POPULAR_BANGS:
            skipped += 1
            continue

        # Filter by category if specified
        if category_filter and bang.get('c', '').lower() != category_filter.lower():
            skipped += 1
            continue

        # Create rules for main trigger
        rules = create_redirect_rule(bang, trigger, engines)
        redirects.extend(rules)
        processed += 1

        # Optionally include aliases
        # When include_aliases is True and we matched the main trigger,
        # include all aliases without additional filtering
        if include_aliases:
            aliases = bang.get('ts', [])
            for alias in aliases:
                alias_rules = create_redirect_rule(bang, alias, engines)
                redirects.extend(alias_rules)

        # Apply limit after filtering
        if limit and processed >= limit:
            break

    print(f"Processed {processed} bangs, skipped {skipped}")
    print(f"Generated {len(redirects)} redirect rules")

    return redirects


def main():
    parser = argparse.ArgumentParser(
        description='Convert Kagi bangs to Redirector format',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument('--output', '-o', default='kagi-bangs-redirector.json',
                        help='Output JSON file')
    parser.add_argument('--bangs-url', default=DEFAULT_BANGS_URL,
                        help='URL to fetch bangs.json from')
    parser.add_argument('--local-bangs', '-l',
                        help='Use a local bangs.json file')
    parser.add_argument('--engines', '-e', nargs='+',
                        default=['google'],
                        choices=list(SEARCH_ENGINES.keys()),
                        help='Search engines to create rules for')
    parser.add_argument('--include-aliases', '-a', action='store_true',
                        help='Include bang aliases as separate rules')
    parser.add_argument('--category', '-c',
                        help='Only include bangs from specific category')
    parser.add_argument('--list-categories', action='store_true',
                        help='List all categories and exit')
    parser.add_argument('--popular', '-p', action='store_true',
                        help='Only include popular/common bangs (~100 most useful)')
    parser.add_argument('--limit', type=int,
                        help='Limit to first N bangs')
    parser.add_argument('--triggers', '-t',
                        help='Comma-separated list of specific bang triggers to include')
    parser.add_argument('--dry-run', '-n', action='store_true',
                        help='Show stats without writing file')
    parser.add_argument('--all-engines', action='store_true',
                        help='Create rules for all supported search engines')
    parser.add_argument('--list-popular', action='store_true',
                        help='List popular bang triggers and exit')

    args = parser.parse_args()

    # Fetch or load bangs
    if args.local_bangs:
        bangs = load_local_bangs(args.local_bangs)
    else:
        bangs = fetch_bangs(args.bangs_url)

    # List popular bangs if requested
    if args.list_popular:
        print(f"\nPopular bang triggers ({len(POPULAR_BANGS)} triggers):")
        for trigger in sorted(POPULAR_BANGS):
            print(f"  !{trigger}")
        return

    # List categories if requested
    if args.list_categories:
        categories = get_all_categories(bangs)
        print("\nAvailable categories:")
        for cat in sorted(categories):
            count = sum(1 for b in bangs if b.get('c') == cat)
            print(f"  {cat}: {count} bangs")
        return

    # Parse specific triggers if provided
    specific_triggers = None
    if args.triggers:
        specific_triggers = set(t.strip().lower() for t in args.triggers.split(','))
        print(f"Filtering to specific triggers: {', '.join(sorted(specific_triggers))}")

    # Determine which engines to use
    engines = list(SEARCH_ENGINES.keys()) if args.all_engines else args.engines
    print(f"Creating rules for search engines: {', '.join(engines)}")

    if args.popular:
        print("Using popular bangs filter")

    # Convert bangs
    redirects = convert_bangs(
        bangs,
        engines,
        include_aliases=args.include_aliases,
        category_filter=args.category,
        popular_only=args.popular,
        limit=args.limit,
        specific_triggers=specific_triggers
    )

    if args.dry_run:
        print("\nDry run - no file written")
        return

    # Create output object
    output = {
        "createdBy": "Kagi Bangs Converter for Redirector",
        "createdAt": datetime.utcnow().isoformat() + "Z",
        "version": "1.0",
        "source": "https://github.com/kagisearch/bangs",
        "redirects": redirects
    }

    # Write output
    print(f"\nWriting to {args.output}...")
    with open(args.output, 'w', encoding='utf-8') as f:
        json.dump(output, f, indent=2)

    print(f"Done! Import {args.output} into Redirector to use Kagi bangs.")
    print(f"\nUsage examples:")
    print(f"  !g python tutorial     → Search Google for 'python tutorial'")
    print(f"  !w artificial intelligence → Search Wikipedia")
    print(f"  !yt music video        → Search YouTube")


if __name__ == '__main__':
    main()
