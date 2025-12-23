Use Conventional Commits standard:
```
<type>[optional scope]: <description>
    
[optional body]

[optional footer(s)]
```
For the optional body, follow the following guidelines:
    - Use the body to explain what and why vs. how.
    - Be as concise and clear as possible, don't point out single small changes such as "changed type from list to List" or list out every single change. Instead, focus on the overall feature or change.

For the optional footer(s), follow the following guidelines:
    - Separate multiple footers with a blank line.
    - Each footer consists of a <token>, a colon, and a <value> (e.g. `BREAKING CHANGE: <breaking change>`).
    - The <token> of a breaking change footer MUST be `BREAKING CHANGE`.