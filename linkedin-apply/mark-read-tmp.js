const { ImapFlow } = require('imapflow');

(async () => {
  const client = new ImapFlow({
    host: 'imap.gmail.com',
    port: 993,
    secure: true,
    auth: { user: 'jrohit54@gmail.com', pass: 'nscbryzuficvqzdi' },
    logger: false,
  });

  await client.connect();
  const lock = await client.getMailboxLock('INBOX');

  try {
    // Find unread messages
    const msgs = await client.search({ unseen: true });
    console.log(`📬 Unread messages found: ${msgs.length}`);

    if (msgs.length === 0) {
      console.log('✅ No unread messages.');
    } else {
      // Print subject lines before marking read
      for await (const msg of client.fetch(msgs.slice(0, 10), { envelope: true })) {
        console.log(`  • [${msg.uid}] ${msg.envelope.subject} — from: ${msg.envelope.from?.[0]?.address}`);
      }

      // Mark all unread as read
      await client.messageFlagsAdd(msgs, ['\\Seen']);
      console.log(`\n✅ Marked ${msgs.length} message(s) as read.`);
    }
  } finally {
    lock.release();
    await client.logout();
  }
})().catch(e => console.error('❌ Error:', e.message));
