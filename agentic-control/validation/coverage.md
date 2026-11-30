# Coverage reconciliation

53 unittest methods passed on Python 3.13.5. Some map to multiple draft oracles; a mapped ID does not mean all production semantics are exercised. All checks are in-process synthetic fixtures. T08–T12 share a loop testing every non-PASS enum value with a valid MAC. T02 additionally has a deliberately faulty trusted evaluator test. Test report is the actual run.

| Status | Draft oracle IDs |
|---|---|
| Exercised in modeled subset (not full production verification) | T01–T05, T07–T23, T28, T32–T34, T37–T41, T43–T48, T50, T52, T56–T57, T61–T64, T66–T68 |
| Partial mock coverage only | T24, T25, T35, T65 |
| Not implemented/tested | T06, T26, T27, T29–T31, T36, T42, T49, T51, T53–T55, T58–T60 |

Totals: 52 IDs with some executable coverage (48 modeled, 4 partial); 16 deferred. No front-end tests, real resource aliases, external evidence bytes, durable replay, crash recovery, external effect reconciliation, actual bypass, or completion verification. T39 uses a byte cap and catches parser recursion errors, not a separately configurable nesting limit. T32/T66 use a mock health flag; no host integrity measurement. T04 verifies denial of a required action, not a full obligation lifecycle. T28 checks accepted flag, not semantic review evidence. T35 checks admission budget only. T41 rejects non-ASCII identifiers rather than implementing general Unicode resource identity. T63 is a seeded property sample over exact-match rules, not a general proof.
