# Prerequisite

1. Install [nsk](https://github.com/netSkopePlatformEng/nsk) and add [configurations](https://github.com/netSkopePlatformEng/nsk) for prod and nonprod envs.
2. Install python3

# Usage

## Control Flag

Enable a control flag on qa01
```
./control_flag.py <FLAG NAME> --enable --cluster qa01 --nsk
```

Read a control flag on qa01
```
./control_flag.py <FLAG NAME> --read --cluster qa01 --nsk
```

Read help
```
./control_flag.py --help
```

## Feature Flag

Read help
```
./feature_flag.py --help
```

Read a feature flag for a single tenant on qa01:
```
./feature_flag.py <FLAG> --cluster qa01 --tenant 1072 --nsk
```

Enable a feature flag for a single tenant on qa01:
```
./feature_flag.py <FLAG> --set "1" --cluster qa01 --tenant 1072 --nsk
```

Disable a feature flag for a single tenant on qa01:
```
./feature_flag.py <FLAG> --set "0" --cluster qa01 --tenant 1072 --nsk
```
