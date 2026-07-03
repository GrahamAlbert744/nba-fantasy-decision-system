\# Flaim Waiver Snapshot Capture Prompt



Use this prompt to capture Yahoo/Flaim roster and free-agent context for the NBA Fantasy Decision System.



\## League context



\- Platform: Yahoo

\- Sport: Basketball

\- League ID: 466.l.3706

\- Team ID: 9

\- Season year: 2025

\- Season: 2025-26

\- League: Lou Williams Memorial League

\- Team: Dame Time Management



\## Prompt to paste into Flaim Fantasy



Use platform="yahoo", sport="basketball", leagueId="466.l.3706", teamId="9", seasonYear=2025.



Please return structured data for my Yahoo fantasy basketball league that can be saved as raw JSON for a Python waiver-wire workflow.



Return:



1\. My current roster

&#x20;  - player name

&#x20;  - player key if available

&#x20;  - player ID if available

&#x20;  - NBA team

&#x20;  - fantasy eligible positions

&#x20;  - selected roster slot

&#x20;  - injury/status flag if available



2\. Current free agents or available players

&#x20;  - player name

&#x20;  - player key if available

&#x20;  - player ID if available

&#x20;  - NBA team

&#x20;  - fantasy eligible positions

&#x20;  - percent owned if available

&#x20;  - injury/status flag if available



3\. League metadata

&#x20;  - platform

&#x20;  - sport

&#x20;  - league ID

&#x20;  - league name

&#x20;  - team ID

&#x20;  - team name

&#x20;  - season year

&#x20;  - season label

&#x20;  - scoring type if available

&#x20;  - roster settings if available



Format the output as clean JSON-style structured data if possible.



Do not provide fantasy advice in this response. The goal is raw data capture for the Python pipeline.



\## Expected local save paths



Save the roster response to:



```text

data/raw/flaim\_roster\_raw\_latest.json

