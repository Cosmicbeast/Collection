# File and media storage: System design concepts | WhiteBox

Source: https://whitebox.ac/system-design/concepts/file-storage

---

System Design

40 of 63 lessons read

· 400 XP

63%

Distributed

Performance

Overview

Curriculum

1. 1  Foundations   8/8
2. 2  Data   10/11
3. 3  Messaging and streams   9/11
4. 4  Patterns   9/12
5. 5  Scale and reliability   3/11
  1. [Load balancing](https://whitebox.ac/system-design/concepts/load-balancing)
  2. [CDNs and edge caching](https://whitebox.ac/system-design/concepts/cdn)
  3. [File and media storage](https://whitebox.ac/system-design/concepts/file-storage)
  4. [Consistent hashing](https://whitebox.ac/system-design/concepts/consistent-hashing)
  5. [Unique IDs](https://whitebox.ac/system-design/concepts/unique-ids)
  6. [Observability](https://whitebox.ac/system-design/concepts/observability)
  7. [SLOs and error budgets](https://whitebox.ac/system-design/concepts/slos)
  8. [Deployments and migrations](https://whitebox.ac/system-design/concepts/deployments)
  9. [Case study: URL shortener](https://whitebox.ac/system-design/concepts/url-shortener)
  10. [Tail latency](https://whitebox.ac/system-design/concepts/tail-latency)
  11. [Multi-region and disaster recovery](https://whitebox.ac/system-design/concepts/multi-region)
6. 6  AI systems   1/10

1. [Software & Systems](https://whitebox.ac/spaces/system-design)
2. / [Scale and reliability](https://whitebox.ac/system-design/roadmap)

Lesson 3 of 11

# File and media storage

Keep bytes in object storage and metadata in a database, use presigned and multipart uploads, process media asynchronously and serve it through a CDN.

2,725 words · 13 min read   Ultra Premium Useful background: [CDNs and edge caching](https://whitebox.ac/system-design/concepts/cdn), [Data modeling](https://whitebox.ac/system-design/concepts/data-modeling), [Message queues](https://whitebox.ac/system-design/concepts/queues)

## Object storage keeps the bytes; a database keeps what they mean

*Object storage* keeps files as objects addressed by a key, such as `uploads/u42/7f3c.jpg` in a bucket. Amazon S3, Google Cloud Storage and Azure Blob Storage offer the same small set of operations over HTTP: put an object, get it or a byte range of it, delete it, and list keys by prefix. There are no directories, no in-place edits and no queries over the contents. In exchange, a bucket holds an effectively unlimited number of objects, stores each one redundantly, and serves many clients reading in parallel.

A product that handles photos, videos or documents therefore splits every file into two records. The *blob*, the bytes themselves, goes to object storage. The *metadata*, meaning the owner, original name, size, content type, checksum, processing status and the keys of resized copies, goes into an ordinary database row. Questions such as "Asha's photos from last week" or "videos still processing" run against the rows; the object store only ever answers "give me this key".

Bytes stay out of the database because of their size and how they are read. A 900 MB video stored as a database value would pass through the database's buffer pool, write-ahead log, replicas and backups, and every download would hold a database connection while it streamed. Object storage is built for large sequential reads and writes, costs far less per gigabyte, and can hand a byte range straight to a video player or a CDN.

Input

Asha uploads beach.jpg, 8 MB

Output

object uploads/u42/7f3c.jpg in the bucket; row {id: 7f3c, owner: 42, size: 8000000, type: image/jpeg, status: uploaded}; a worker adds thumbnails later

## Follow video uploads as they grow

Where do the bytes of an upload travel, and what do they hold up on the way? The scenario below follows a video app as its uploads grow, in seven steps: through the app servers, straight to object storage, in parts, and then through processing. Step through it with Next, or press Play all.

Its numbers come from a small model. A video is 900 MB and a phone uploads at 40 Mbit/s, so an upload takes 3 min. The app servers have 200 workers between them, and a request holds one worker until it is answered: 20 ms for a page request or a small call, and 2,000 page requests arrive every second. Workers busy is arrivals a second times seconds held, and a request that finds no free worker is refused. From step 4 on, 1 upload in 4 loses its connection once, 60% of the way through. Transcoding one video takes 90 seconds: a transcoder machine does one at a time, and on the app servers it holds a worker for that long. Video in is the bytes of video that reach the app servers each second, from the phones or from object storage. The drawing counts traffic in bytes, so a flow with more dots on it carries more megabytes a second, and a red dot is a refused request or bytes lost to a dropped connection.

Through the app servers, 4,000 uploads an hour wanted 240 workers of 200, and the 833.3 MB a second of video that came in went straight back out to object storage, unread. A presigned URL took the app out of the path of the bytes, and the same uploads then cost it two small calls each. Multipart uploads cut what an interrupted phone sends again from 540 MB to 40 MB.

Processing made the same point a second time. Done inside the request, transcoding filled the pool that presigned URLs had emptied. Done from a queue, a busy evening made videos slower to appear, 21.5 min at worst instead of 1.5 min, and refused nobody. The rest of this lesson takes the pieces one at a time: how objects and keys behave, presigned URLs, multipart uploads, and then the processing pipeline and the row that tracks each file through it.

## Keys, whole-object writes and consistency

An object is written in one piece. Changing one byte of a 900 MB video means uploading a new object, either under the same key, which replaces the old one, or under a new key. Because two writers can race on the same key, most applications never overwrite: each upload gets a fresh key, often a random id or a hash of the content, and the metadata row points at the current key. A content hash as the key also deduplicates identical files, at the cost of reading the whole file to compute the hash.

Since December 2020, Amazon S3 has given strong read-after-write consistency for PUT and DELETE, including listings: a GET after a successful PUT returns the new object. Two concurrent PUTs to one key resolve as last writer wins, and no operation updates several keys atomically. A metadata row and its object cannot change together in one transaction either, so the application orders its writes so that a crash leaves a state it can finish or clean up, as the upload flow below does.

Keys are flat strings. The slashes in `uploads/u42/7f3c.jpg` are characters that listing calls can group by, not directories. Renaming a "folder" means copying and deleting every object under the prefix, so treat keys as permanent identifiers and keep human-facing names in the metadata.

## Presigned URLs let clients upload straight to storage

The simplest upload path sends the file to the application server, which forwards it to storage. Every byte then crosses the app server twice, and the request occupies a worker for the whole transfer: 180 seconds for a 900 MB video sent at 40 Mbit/s. A *presigned URL* takes the app server out of the data path. The server authenticates the user, chooses the key and signs a URL that allows a PUT to that one key until an expiry time. The phone uploads directly to storage with that URL, and the app server handles only small JSON requests before and after.

Python

import uuid

3 lines

```
s3 = boto3.client("s3")def start_upload(user_id: int, content_type: str) -> dict:    key = f"uploads/u{user_id}/{uuid.uuid4().hex}"    db.insert_file(key=key, owner=user_id, status="pending")    url = s3.generate_presigned_url(        "put_object",        Params={"Bucket": "media", "Key": key, "ContentType": content_type},        ExpiresIn=600,    )    return {"key": key, "url": url}
```

The server records a pending row, then signs a 10 minute PUT for a key it chose.

db.insert_file

stands for the application's own data layer.

The signature covers the bucket, key, method and expiry, plus any signed headers such as the content type. A URL signed with an IAM user's long-term credentials can last at most seven days, and one signed with temporary credentials stops working when they expire. Keep expiries short, minutes rather than days, because anyone holding the URL can use it.

A presigned PUT does not cap the size of what is uploaded. AWS documents a size range only for browser form uploads, through a POST policy with a `content-length-range` condition. Treat whatever arrives as untrusted: after the upload, read the stored object's real size and inspect its first bytes to confirm the type, instead of trusting the declared `Content-Type`.

## Multipart uploads split a large file into retryable parts

A single PUT to S3 is limited to 5 GB, and one long request is fragile: a phone that loses signal at 60% of a 900 MB upload starts again from zero. A *multipart upload* splits the file into parts. The client, or the server on its behalf, creates an upload and receives an upload id, sends each part as its own PUT with a part number, and finally calls complete with the part numbers and the ETag each part returned. Storage assembles the object only at completion; until then readers see nothing.

S3 parts must be between 5 MiB and 5 GiB, except the last, and one upload can have at most 10,000 parts. Those two limits set the largest possible object, which AWS raised to 50 TB in December 2025. AWS recommends multipart for objects of 100 MB or more. With presigned URLs the server signs one URL per part number, and the client can send several parts in parallel, which helps when a single connection cannot use all the available bandwidth.

The cost of a failure shrinks to one part. If the connection drops during part 6 of a 9-part upload, parts 1 to 5 are already stored and only part 6 is sent again. Google Cloud Storage gives the same property through resumable uploads: the client asks how many bytes the server holds and continues from that offset, within a session that stays valid for up to a week.

Abandoned uploads still cost money. Parts of an upload that was never completed or aborted are billed as storage until something removes them, and a client that crashes halfway never sends the abort. A bucket lifecycle rule with `AbortIncompleteMultipartUpload` deletes them after a set number of days.

## Upload a photo and two videos three ways

Where do the bytes travel, and what does a dropped connection cost? Send an 8 MB photo, a 900 MB video and a 6.4 GB raw video through the app server, as one presigned PUT and as a presigned multipart upload, with and without a drop at 60%.

Photo, 8 MB

Video, 900 MB

Raw video, 6.4 GB

Through the app server

One presigned PUT

Presigned multipart

Connection drops at 60%

Attempt 1· phone to app server to storage

Phone sends

900 MB

Through app servers

1.8 GB

Upload time

3 min

App worker busy

3 min

Every byte enters the app server and leaves it again, and one worker stays busy for the whole upload.

The phone uploads at 40 Mbit/s, which is 5 MB a second. Sizes are decimal: 1 GB is 1,000 MB.

For the 900 MB video, the app-server path moves 1.8 GB through the application and holds a worker for 3 minutes, while both presigned paths move nothing through it. With the drop, a single request starts over, so the phone sends 1,440 MB and needs 4 min 48 s; multipart loses only the 40 MB already sent of part 6 and finishes after 940 MB. The 6.4 GB file cannot go up as one PUT at all. For the 8 MB photo, multipart is a single part and saves nothing, which is why it is reserved for large files.

## Process images and video in the background after the upload

Uploaded media is rarely served as it arrived. A photo needs thumbnails at a few widths, a compact format such as WebP or AVIF, its orientation corrected and its location metadata removed. A video needs transcoding into several resolutions and bitrates and a poster frame. This work takes seconds to minutes, so workers do it after the upload, and the metadata row records its progress.

Storage can start the pipeline. S3 event notifications announce each new object to a queue, a topic, a Lambda function or EventBridge, usually within seconds but sometimes a minute or more later. They are delivered at least once and in no guaranteed order, so the worker must tolerate duplicates. Derive output keys from the input, such as `derived/7f3c/w320.webp`, so a repeated job overwrites the same objects, and move the row from `processing` to `ready` with a conditional update. The other trigger is a `complete` call from the client, which lets the server verify the object and enqueue the job itself; the two can be combined, with the storage event catching clients that never call complete.

Video is usually prepared for adaptive streaming. HTTP Live Streaming (HLS, RFC 8216) cuts each rendition into short media segments listed in a media playlist, and a master playlist lists the renditions at different bitrates. The player downloads segments over plain HTTP and switches renditions as its bandwidth changes. Every segment is an ordinary cacheable file, which is why video delivery fits object storage behind a CDN.

## The metadata row tracks each file through the pipeline

| Status | Set by | Meaning | If it stays there |
|---|---|---|---|
| pending | The start-upload call | A key and URL were issued; bytes may never arrive | A cleanup job deletes the row once the URL has expired, and a lifecycle rule removes stray parts |
| uploaded | The complete call or a storage event | The object exists and passed the size and type checks | Its job was lost; a sweeper re-enqueues rows older than a few minutes |
| processing | A worker, with a conditional update | Derived files are being written | The worker crashed; the queue redelivers the job, which repeats safely |
| ready | A worker, with a conditional update | Every rendition exists and the app may show the file | This is the final state |
| failed | A worker | The file was corrupt, too long or rejected by a scan | The owner sees the reason; the object is deleted or quarantined |

## Serve files through a CDN from a private bucket

Reads dominate media traffic: a photo uploaded once may be viewed thousands of times. A CDN serves those reads from locations near users and keeps them off the bucket. The bucket itself stays private and accepts requests only from the CDN; on AWS, CloudFront's origin access control gives the distribution its own identity that the bucket policy can allow.

Public files can carry long cache lifetimes because their keys never change. A new avatar gets a new key and the metadata row points at it, so no purge is needed. Private files, such as a document shared with two people, need a check on every request: the app verifies access and returns a short-lived signed URL, for the object or for the CDN, which the browser then fetches directly.

Serve user uploads from a domain separate from the application. An HTML or SVG file served from the app's own origin can run script with the viewer's session, and a separate domain keeps such a file isolated even if a type check misses it.

What stays true

Users see a file only when its metadata row says ready, and every key that a ready row names exists in storage.

The order of writes keeps this true. The row is created as pending before any bytes exist, storage writes finish before the row advances, and readers filter on the status. A crash at any step leaves a pending, uploaded or processing row that a sweeper can finish or remove, and never a ready row that points at a missing object.

## File storage designs that break under real uploads

1. Upload files through the application servers. The issueTwo hundred users uploading 900 MB videos at once hold 200 workers for three minutes each and push 360 GB through the app tier. The fixIssue presigned URLs and keep the app server on the control path only.
2. Store files in a database column. The issueEvery 900 MB video swells the write-ahead log, the replicas and the nightly backup, and a slow download holds a database connection for minutes. The fixStore the bytes in object storage and keep the key, size, type and status in the row.
3. Trust the declared content type and size. The issueA user uploads an HTML file labeled image/jpeg; served from the app's domain, it runs script with each viewer's session. The fixCheck the stored object's real size and leading bytes, re-encode images, and serve uploads from a separate domain.
4. Assume each storage event arrives exactly once. The issueA duplicate notification starts a second transcode that writes new random keys, leaving orphaned renditions and a row pointing at whichever job finished last. The fixDerive output keys from the input and advance the row with a conditional update.
5. Leave abandoned multipart uploads in the bucket. The issueClients that crash mid-upload leave parts that are billed every month and never appear in an ordinary object listing. The fixAdd an `AbortIncompleteMultipartUpload` lifecycle rule and expire pending rows.

## File storage in feeds, sharing and media apps

### Related topics

- [CDNs and edge caching →](https://whitebox.ac/system-design/concepts/cdn)Edge caching, cache keys and purges for the files this pipeline produces.
- [Message queues →](https://whitebox.ac/system-design/concepts/queues)Processing jobs run from a queue with visibility timeouts, retries and a dead letter queue.
- [Data modeling →](https://whitebox.ac/system-design/concepts/data-modeling)The metadata row is ordinary data modeling: ownership, status and references to objects.
- [Idempotency keys →](https://whitebox.ac/system-design/concepts/idempotency)Repeated storage events and retried complete calls must not process a file twice.

## Further reading

- [docs.aws.amazon.com Amazon S3: Multipart upload Creating, uploading, completing and aborting multipart uploads, and how parts are billed. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/AmazonS3/latest/userguide/mpuoverview.html)
- [docs.aws.amazon.com Amazon S3: Multipart upload limits Part sizes, part counts and the largest object size. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/AmazonS3/latest/userguide/qfacts.html)
- [docs.aws.amazon.com Amazon S3: Sharing objects with presigned URLs Who can sign a URL, how long it lasts and what it allows. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html)
- [docs.aws.amazon.com Amazon S3: Event notifications Destinations, at-least-once delivery and ordering of object events. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/AmazonS3/latest/userguide/EventNotifications.html)
- [docs.aws.amazon.com Amazon S3: Consistency model Strong read-after-write consistency, last writer wins, and no multi-key transactions. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html#ConsistencyModel)
- [docs.cloud.google.com Google Cloud Storage: Resumable uploads Continuing an interrupted upload from the offset the server holds. docs.cloud.google.com (opens in a new tab)](https://docs.cloud.google.com/storage/docs/resumable-uploads)
- [docs.aws.amazon.com Amazon CloudFront: Restricting access to an S3 origin Origin access control for a private bucket behind a CDN. docs.aws.amazon.com (opens in a new tab)](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html)
- [rfc-editor.org RFC 8216: HTTP Live Streaming Media segments, playlists and variant streams for adaptive bitrate video. rfc-editor.org (opens in a new tab)](https://www.rfc-editor.org/rfc/rfc8216.html)
- [usenix.org Beaver et al.: Finding a needle in Haystack (OSDI 2010) Facebook's photo store, built after per-file metadata made each photo read cost several disk operations. usenix.org (opens in a new tab)](https://www.usenix.org/conference/osdi10/finding-needle-haystack-facebooks-photo-storage)

Read

Previous lesson:CDNs and edge caching

Next lesson:Consistent hashing

0

## Comments

No comments yet.

Post

## On this page

1. [Blobs and metadata](https://whitebox.ac/system-design/concepts/file-storage#concept)
2. [Uploads as they grow](https://whitebox.ac/system-design/concepts/file-storage#uploads-grow)
3. [How objects behave](https://whitebox.ac/system-design/concepts/file-storage#object-model)
4. [Presigned uploads](https://whitebox.ac/system-design/concepts/file-storage#presigned)
5. [Multipart uploads](https://whitebox.ac/system-design/concepts/file-storage#multipart)
6. [Upload a file](https://whitebox.ac/system-design/concepts/file-storage#lab)
7. [Processing pipeline](https://whitebox.ac/system-design/concepts/file-storage#pipeline)
8. [File states](https://whitebox.ac/system-design/concepts/file-storage#states)
9. [Serving through a CDN](https://whitebox.ac/system-design/concepts/file-storage#delivery)
10. [What stays true](https://whitebox.ac/system-design/concepts/file-storage#invariant)
11. [Common mistakes](https://whitebox.ac/system-design/concepts/file-storage#mistakes)
12. [Related topics and practice](https://whitebox.ac/system-design/concepts/file-storage#see-also)
13. [Further reading](https://whitebox.ac/system-design/concepts/file-storage#reading)
