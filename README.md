# ganes

`confdiff.py` reports what changed between two versions of a configuration file (JSON, TOML or INI), comparing settings instead of text lines.

## Exit status first

Most people want this in a deploy script, so:

| Code | Meaning |
|---:|---|
| 0 | same settings |
| 1 | something differs |
| 2 | a file could not be read or parsed, or an `--ignore` pattern is bad |

Reordered keys, reindentation and comments are not differences.

## Output

```
$ python3 confdiff.py old.json new.json
```

```text
~ db.host: "localhost" -> "db.internal"
~ db.password: "***" -> "***"
~ plugins[1]: "log" -> "metrics"
+ plugins[2] = "log"
- server.debug = true
~ server.port: 8080 -> "8080"
+ server.workers = 4
2 added, 1 removed, 4 changed
```

Three things in there deserve a word.

`server.port` changed even though it looks the same: a number became a string. Type changes are reported because they break programs.

`db.password` changed, and you are told so without seeing either value. Any path containing `password`, `passwd`, `secret`, `token`, `api_key`, `apikey` or `private_key` (any case) is masked. `--show-secrets` turns that off.

`plugins` shows two lines for one insertion. Lists are compared position by position, so inserting near the front makes later items look changed.

## Options

`--ignore REGEX` drops paths that match anywhere in the dotted name. It can be repeated, and ignored changes do not affect the exit status.

`--json` prints a list of objects with `path`, `change`, and `old` and/or `new`. Masking applies there as well.

`--format json|toml|ini` overrides the file extension, which is handy for names like `app.config.bak`. Extensions `.cfg` and `.conf` are read as INI.

## In a script

```sh
python3 confdiff.py live.toml proposed.toml --ignore '^build\.' > changes.txt
case $? in
  0) echo "nothing to deploy" ;;
  1) cat changes.txt ;;
  *) echo "could not compare" >&2; exit 1 ;;
esac
```

The last line of the text report is always the count, even when it is all zeros. Changes are listed in path order, so two runs over the same pair of files print the same thing and the reports themselves can be compared or attached to a review.

## Path names

Nested keys are joined with dots and list items take `[0]`, `[1]`. A key that itself contains a dot or bracket is written in quotes, as in `hosts."example.test".port`.

## Where it falls short

- TOML needs Python 3.11 or later; JSON and INI work from 3.10.
- INI has no types, so every value is compared as a string. A `[DEFAULT]` section is also merged into the other sections, so one edit there can appear several times.
- Masking goes by key name only. A password embedded in a connection URL under a key like `db.url` is printed in full.
- YAML is not supported, because the standard library has no parser for it.
- A file named `.conf` that is not really INI, such as an nginx config, will fail to parse and exit 2.
