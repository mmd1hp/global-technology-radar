# Global Technology Radar

## Installation

Create a public GitHub repository and copy this directory, including .github, to its root. Enable Actions and permit workflows to write repository contents. The default branch must accept commits from the workflow. Run Technology Radar manually once to check collection. Daily collection runs at 06:27 UTC. Each Friday after the Friday–Thursday reporting week closes, weekly.md contains the report. The first report may cover a partial week.

For local use with Python 3.12, install the parser with `python -m pip install -r requirements.txt`, run `python -m unittest -v`, then run `python radar.py`. Local runs collect data without sending messages. Dates use UTC.

## Discord setup

Create one incoming webhook in each desired Discord channel. In GitHub repository settings, under Secrets and variables → Actions, create a repository secret named DISCORD_WEBHOOKS. Its value is one JSON object mapping channel names without # to their webhook URLs. Example with a placeholder:

    {"weekly-report":"YOUR_DISCORD_WEBHOOK_URL"}

Supported keys are the six category names in config.json, research-papers, github-trending, early-signals, cross-industry-opportunities, weekly-report and worth-learning. Missing keys skip a channel. The report uses one message per active channel per week. Source text cannot trigger mentions. The local command for delivery is `python radar.py --send`.

## Architecture

    Daily Actions timer → bounded public endpoint reads → URL and headline deduplication
      → weekly JSON samples → phrase clusters → weighted scores and lifecycle rules
      → weekly.md → optional Discord webhooks → commit data and delivery receipts

collect.py handles transport and parsing. engine.py calculates features. radar.py manages sampling, retention, publishing and recovery. No database service, model, hosted feed proxy or paid API is needed. Standard public GitHub runners are free under [GitHub's billing rules](https://docs.github.com/en/billing/concepts/product-billing/github-actions). The job skips private repositories, limits runs to eight minutes and uses no artifact uploads. Inspect Actions run durations for usage.

## How to read the results

Counts measure distinct sampled links first observed during the week. Repository snapshots can appear in successive weeks. Headlines provide candidate names and phrases of one to three words. Identical sets of matching stories share a cluster. Multi-story clusters and single repositories qualify. A document-frequency and inverse-frequency product breaks ties. Unknown names qualify without adding keywords. New topical clusters can have no assigned category.

Scores combine normalized signals with the weights in config.json. Unknown star and baseline-dependent signals drop out of the denominator. Zero observed deployment phrases is a sample count. It cannot establish zero real adoption. Stars are snapshots from a search of young repositories, a proxy for GitHub Trending. Changes use repositories present in both samples. Hostnames approximate independent sources. Research growth uses sampled research stories, including university coverage. Confidence reflects repeated observation and corroboration. Ranking weights and stage thresholds are heuristics without predictive validation.

Reports separate original headlines, measured counts and opportunity hypotheses. A reported breakthrough needs expert review. Multiple publishers can repeat one press release. Feed outages, sampling limits, English-only matching, first-week bias, renamed technologies and generic phrases can affect rank. A topic dropping below the reporting threshold has no measured decline. Investment, hiring, technology maturity and market size require independent confirmation.

## Configuration

Add a source row to config.json with a display name, group, adapter and HTTPS endpoint. The rss adapter supports RSS and Atom using feedparser. The papers and repos adapters consume the supported JSON schemas. Add another adapter in collect.py for other formats. Review publisher conditions, then test parsing and inspect logs before enabling a new endpoint. Direct feeds avoid running RSSHub. Each run normally makes one request per source. Rate-limit responses skip that source. Temporary server errors get one retry. Provider quotas and availability can change.

Add a category with a priority percentage and a case-insensitive regular expression. Add its matching webhook key if needed. Change weights to nonnegative values with a positive total. retention_weeks controls active JSON files. Git keeps earlier committed versions in repository history.

## Troubleshooting

If a source shows zero items or unavailable, check its URL and response type. Bot restrictions may differ on GitHub runners. Other sources continue. An all-source outage marks the run failed. If there is no report, check that data exists for the preceding UTC week. If notifications fail, check channel names, webhook permissions and response codes in Actions. Delivery retries on the next run while that week is current. A crash after Discord accepts a message but before Git persists the receipt can cause a duplicate. A denied push requires repository write permission and a compatible branch rule.
