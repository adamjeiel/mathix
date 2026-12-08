# Security policy

## Supported versions

Only the latest release of Mathix receives security fixes.

## Reporting a vulnerability

Please **do not** open a public issue for a security problem. Use GitHub's private
reporting instead: on the repository page open **Security** > **Report a vulnerability**.
Describe what you found, how to reproduce it and which version you used.

You can expect an answer within a few days. Mathix is a small project maintained by one person,
so a fix may take a while, but you will be told what is happening.

## What counts

Mathix works offline on local Markdown files. Problems that matter most are the ones where a
crafted note, library folder, backup or configuration file could make Mathix overwrite or read
files outside the library, run a program, or lose the user's text.
