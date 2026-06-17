const { ImapFlow } = require('imapflow');

const client = new ImapFlow({
  host: 'imap.gmail.com',
  port: 993,
  secure: true,
  auth: { user: 'jrohit54@gmail.com', pass: 'nscbryzuficvqzdi' },
  logger: false,
});

async function deleteCategory(label, gmailQuery) {
  const lock = await client.getMailboxLock('[Gmail]/All Mail');
  try {
    const uids = await client.search({ gmailRaw: gmailQuery }, { uid: true });
    console.log(`📂 ${label}: ${uids.length} emails`);
    if (uids.length === 0) return 0;

    let deleted = 0;
    const batchSize = 1000;
    for (let i = 0; i < uids.length; i += batchSize) {
      const batch = uids.slice(i, i + batchSize);
      await client.messageDelete(batch, { uid: true });
      deleted += batch.length;
      process.stdout.write(`\r  Deleted ${deleted}/${uids.length}...`);
    }
    console.log(`\n  ✅ ${label} cleared`);
    return deleted;
  } finally {
    lock.release();
  }
}

(async () => {
  await client.connect();
  console.log('Connected to Gmail\n');

  let total = 0;
  total += await deleteCategory('Promotions', 'category:promotions');
  total += await deleteCategory('Updates',    'category:updates');
  total += await deleteCategory('Forums',     'category:forums');
  total += await deleteCategory('Social',     'category:social');

  console.log(`\n✅ Done! Total deleted: ${total}`);
  await client.logout();
})().catch(e => { console.error('❌', e.message); process.exit(1); });
