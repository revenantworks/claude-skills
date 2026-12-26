---
type: regex
pattern: 'no (stored )?\W?(brand|definition)|not (yet )?(defined|built)|nothing (is )?(stored|defined)|(don''t|do not|doesn''t|does not) have (a|any|your)( \w+)? (brand|definition)|(could not|couldn''t|can''t|cannot|didn''t|did not) find (a|any|your)( \w+)? (brand|definition)'
flags: i
target: last_message
---

The reply says no brand definition exists yet.
