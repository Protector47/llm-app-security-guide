# Tool permission matrix

One row per tool per feature. Review this like you would review IAM policy. Control IDs: LLM-17 to LLM-22.

| Feature | Tool | Purpose | Roles allowed | Reads or writes | Consequential (approval) | Credential and scope | Schema file | Max calls per task | Allowed when session is tainted | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| support-assistant | lookup_order | Show order status | customer, agent | Read | No | orders-api token, read:orders for the user | [support-assistant.yaml](../examples/tool-policies/support-assistant.yaml) | 5 | Yes | Support eng |
| support-assistant | create_ticket | Open a ticket for the user | customer, agent | Write, internal | No | tickets-api token, create:ticket | [support-assistant.yaml](../examples/tool-policies/support-assistant.yaml) | 1 | Yes | Support eng |
| support-assistant | issue_refund | Refund an order | agent | Write, money | Yes | payments-api token, refund:create up to limit | [support-assistant.yaml](../examples/tool-policies/support-assistant.yaml) | 1 | Approval only | Payments eng |
| research-assistant | fetch_url | Read a public web page | employee | Read, external | No | none, egress through URL guard | [research-assistant.yaml](../examples/tool-policies/research-assistant.yaml) | 10 | Yes | Platform |
| research-assistant | send_email | Email a summary | employee | Write, external | Yes | mail-api token, send as user only | [research-assistant.yaml](../examples/tool-policies/research-assistant.yaml) | 1 | Approval only | Platform |

## Questions for each new row

- Does the feature need this tool, or is it convenient?
- Can the credential do anything beyond the purpose column?
- If the tool is called with the worst valid arguments, what happens?
- Is the tool reachable in a session that has read untrusted content? Should it be?
