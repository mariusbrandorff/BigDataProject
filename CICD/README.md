# Help

## Build and Push
Make sure to be in the root directory.  
Then simply run:
```bash
python CICD/BuildAll.py
```
For help append a `-h`

## Can't push?
Not authorized?  
Get someoneone authorized in Official-Acki.  
They're not authorized?  
Go to github -> settings -> Credentials -> Personal access tokens classic -> New personal access token (classic) -> add write:packages

Now you have the token. (Save this somewhere)

```bash
export CR_PAT=YOUR_TOKEN
```

And login

```bash
echo $CR_PAT | docker login ghcr.io -u USERNAME --password-stdin
```

now try pushing \:)