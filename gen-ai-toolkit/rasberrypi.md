# Raspberry Pi Projects and Resources

To configure passwordless SSH login using SSH keys, follow these steps:

- Generate an SSH Key Pair (on your local machine):

```bash
ssh-keygen -t rsa -b 4096 -C "your_email@example.com"
```

- Use ssh-copy-id to securely copy your public key to the remote server:

```bash
ssh-copy-id user@remote_host
```

## References and Resources

- https://aruljohn.com/blog/python-raspberrypi/
