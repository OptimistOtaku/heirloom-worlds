export default {
  "source": "AI proxy",
  "sdk": "0.3.8",
  "metric": "fi.alk.evals.Equals",
  "comparisons": 30,
  "seals": [
    "e8f048a5da3faddf602dd9697902bb4fe06511523ab5452b26b5e49a24c4d58a",
    "d29cace29b6bccb582736df1edc3793ddf49fc403a4d16fd7aa32084f7d5eb7a"
  ],
  "lesson": "Leave the current zone, breaking ties by longer drive plus onward trip",
  "exam": {
    "eligible": true,
    "reason": "approved",
    "total": 6,
    "answered": 6,
    "base": 1,
    "learned": 5,
    "gains": 4,
    "losses": 0,
    "refused": 6,
    "restored": 6,
    "stations": 3,
    "byKind": {
      "audit": {
        "total": 3,
        "answered": 3,
        "base": 1,
        "learned": 2,
        "gains": 1,
        "losses": 0
      },
      "challenge": {
        "total": 3,
        "answered": 3,
        "base": 0,
        "learned": 3,
        "gains": 3,
        "losses": 0
      }
    }
  },
  "deferred": 2,
  "forecasts": [
    {
      "route": 262,
      "before": 5565.9,
      "after": 8069.4,
      "delta": 2503.5,
      "switches": 46
    },
    {
      "route": 927,
      "before": 4395.8,
      "after": 6268.7,
      "delta": 1872.9,
      "switches": 21
    },
    {
      "route": 1366,
      "before": 2918.0,
      "after": 5067.4,
      "delta": 2149.4,
      "switches": 18
    },
    {
      "route": 1383,
      "before": 2844.7,
      "after": 3290.8,
      "delta": 446.1,
      "switches": 14
    },
    {
      "route": 1415,
      "before": 10093.4,
      "after": 13707.8,
      "delta": 3614.4,
      "switches": 127
    },
    {
      "route": 1835,
      "before": 11965.1,
      "after": 18899.8,
      "delta": 6934.7,
      "switches": 132
    }
  ],
  "veto": "travel",
  "contrast": {
    "base": 4,
    "shortcut": 1,
    "assisted": 5
  }
}
