# DeepSeek integration
The default configuration disables outbound AI and deterministic result creation has no provider dependency. Set the four AI variables in .env.example to enable it locally. The configured base URL is limited to the official HTTPS API and redirects are disabled.

Each generation requires fresh consent. The guided report assistant offers six topics. Communication and learning preferences are prompts for discussion. The historical option requires a previous finalized result for the same form and version. Requests contain scale codes and select rounded scale positions, the selected topic, and the output language. Requests carry no names, account IDs, item responses, timestamps, or free-form user prompts.

The provider uses the documented JSON object mode and verifies output and evidence codes. Output stays in a separate local record. Deletion removes the latest local narrative and cancels any pending write, while a transmitted request remains with the recipient under its data terms.

Responses expose provider token usage and an estimated USD cost when all three operator-supplied rates are set. Reconcile estimates against provider billing. Rejected, timed-out, and retried calls can incur charges for which usage was unavailable. Per-owner and global rate limits apply per worker. Production ingress must apply service-wide limits.

Primary references
- [JSON output and blank-response handling](https://api-docs.deepseek.com/guides/json_mode/)
- [Chat Completions and usage fields](https://api-docs.deepseek.com/api/create-chat-completion/)
- [Current DeepSeek pricing](https://api-docs.deepseek.com/quick_start/pricing/)
