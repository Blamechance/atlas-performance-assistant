# Understanding MongoDB Monitoring Metrics: A Practical Guide  
  
When you're new to MongoDB, diving into the monitoring dashboard can feel like trying to read a foreign language. You're met with a sea of charts and numbers, but what do they all mean? What's good? What's bad? What demands immediate attention?  
  
This is a critical skill for anyone managing or building on MongoDB, from DBAs and DevOps engineers to developers. Understanding these metrics is the key to proactive performance tuning, efficient resource provisioning, and preventing outages before they happen.  
  
Over the years, I've spent a lot of time walking new team members, customers, and SREs through these charts. This article is my attempt to distill that knowledge and help you understand your MongoDB deployment's health a little better.  
  
Let's demystify some of the most important metrics you should be watching.  
  
---  
  
# Core Performance Indicators  
  
These metrics give you a high-level overview of the database's workload and responsiveness.  
  
## 1. OpCounters  
  
### What are OpCounters?  
While OpCounters (operation counters) don't directly signal a health problem, they provide essential context. This metric breaks down the database operations (insert, query, update, delete, etc.) happening over a specific period.  
  
### Why is it important?  
By itself, it tells you what the database is doing. When correlated with other metrics like CPU or disk I/O, it helps you understand why the system is behaving a certain way.  
  
## 2. Operation Execution Times  
  
### What is Operation Execution Times?  
This chart shows the average time, in milliseconds, that database operations take to execute.  
  
### What should I look out for?  
- **Good:** Low values indicate your database is processing requests efficiently  
- **Bad:** Rising values or spikes indicate performance degradation, which could be due to inefficient queries, resource contention, or network issues  
  
By default, MongoDB considers any operation that takes longer than 100ms to be slow. If you see a trend of rising execution times, it's time to use the Query Profiler to investigate and identify the specific queries that are slowing things down.  
  
## 3. Normalized CPU (System & Process)  
  
### What is Normalized CPU?  
CPU is a fundamental resource. In most monitoring tools, you'll see a "normalized" value, which is incredibly helpful. Normalization divides the absolute CPU usage by the number of CPU cores, giving you an easy-to-read percentage from 0-100%.  
  
### Two Types of Normalized CPU  
- **Normalized Process CPU:** Tracks the CPU usage of the mongod process itself. This is your primary indicator of the database's CPU load.  
- **Normalized System CPU:** Tracks the total CPU usage of all processes on the host machine.  
  
### What should I look out for?  
A healthy range for Normalized Process CPU is often between 40-70%.  
  
- **Under 40%:** You might be over-provisioned for your current workload  
- **Over 70% (sustained):** You may be under-provisioned, and the CPU could become a bottleneck  
  
**Important Note:** When provisioning and sizing, CPU should always be considered alongside memory, storage, and IOPS.  
  
## 4. Queues  
  
### What is the Queues metric?  
The Queues metric shows the number of operations waiting for the database to process them. It's a direct measure of demand versus capacity.  
  
### What should I look out for?  
- **Good:** 0. When there are no queues, your database is keeping up with incoming requests  
- **Bad:** Any sustained number greater than zero. A large queue indicates the database cannot process operations in a timely fashion, leading to increased latency for your application  
  
### Common Causes  
Queues are often a symptom of other problems, such as:  
- Inefficient queries that need indexes  
- Hardware bottlenecks (CPU, IOPS)  
- Inefficient data models, such as many applications trying to update the very same document, causing lock contention  
  
---  
  
# Storage and Disk Metrics  
  
## 5. Disk Space Percent Free  
  
### What is Disk Space Percent Free?  
This one is straightforward: it's the percentage of your disk that is available. Monitoring the percentage is often more intuitive than tracking absolute gigabytes free, as it saves you a few mental steps.  
  
### What should I look out for?  
- **Good:** Consistently above 20%  
- **Caution:** Falling below 10%. If available space is fully depleted, your database will stop accepting writes, leading to downtime  
  
**Note:** While 10% of a very large disk is still a lot of space, you may consider setting alerts for this.  
  
## 6. Disk IOPS (I/O Operations Per Second)  
  
### What is Disk IOPS?  
This metric reflects the read and write throughput of your disk. It's crucial to ensure this value stays comfortably below the maximum IOPS provisioned for your hardware.  
  
### What should I look out for?  
If the Disk IOPS metric is consistently high, check the Disk Queue Depth metric - is it also showing a consistently high value (>10) as well? If yes to both, then you should consider increasing your provisioned IOPS or scaling up your cluster to get more RAM (when we can fit more data into our WiredTiger Cache, we will not need to go to the disk to retrieve data as often).  
  
### The Performance Cliff  
If your average IOPS is consistently hovering near the maximum, you are approaching a performance cliff. When disk IOPS are saturated, the storage subsystem cannot service read and write requests in a timely manner. This causes a cascading failure:  
  
1. The database journaling system may block, waiting to write to disk  
2. The storage engine cannot flush modified data from memory to disk in a timely manner (checkpointing)  
3. This leads to a surge in queue length and operation latency, causing the cluster to become unresponsive or stall  
  
### How to Fix  
To fix this, you can either provision more IOPS (which can be costly) or increase your storage size, as IOPS often scale with disk capacity on cloud providers.  
  
**Important Note:** Monitoring the Disk IOPS metrics is more important than the Max Disk IOPS metrics as it is the actual IOPS. Max Disk IOPS records the max IOPS observed and is not representative of your workload.  
  
## 7. Disk Latency  
  
### What is Disk Latency?  
This is the average time, in milliseconds, for read and write operations to complete on the disk. It's a direct measure of your storage performance.  
  
### What should I look out for?  
- **Excellent:** Consistently under 5ms  
- **Acceptable:** Between 5ms and 20ms  
- **Bad:** Sustained latency over 20ms signals a disk bottleneck. If you see latency spiking above 100ms, it's a critical issue that needs immediate investigation with your infrastructure provider  
  
---  
  
# Memory Related Metrics  
  
MongoDB loves memory. It uses RAM to cache your working set (frequently accessed data and indexes), which dramatically reduces the need for slow disk I/O.  
  
## 8. Memory (Resident vs. Virtual)  
  
### What are Resident and Virtual Memory?  
You'll typically see two memory metrics: virtual and resident. While virtual memory is the total address space allocated by the process, resident memory is the one to watch. It shows the actual amount of physical RAM the mongod process is using.  
  
### What should I look out for?  
After your database has been running for a while and has loaded its working set into memory, the resident memory usage should stabilize into a relatively flat line. This indicates it has reached a steady state.  
  
## 9. Cache Ratio (Fill & Dirty)  
  
### What is Cache Ratio?  
The WiredTiger storage engine uses an internal cache to hold data.  
  
### Cache Fill Ratio  
This measures how full that cache is. In a healthy, active deployment, this value should hover around 80%. If your working set (the data you access frequently) fits in memory, this ratio will be high. If it approaches 100%, it could mean your working set is larger than your cache. Increasing the instance's RAM could reduce disk I/O and improve performance.  
  
### Dirty Fill Ratio  
This represents the percentage of the cache that contains "dirty" data—data that has been modified in memory but not yet written (flushed) to disk. This value should stay below 5%. If it consistently goes above this, MongoDB may employ application threads to help with data eviction, directly degrading your database's performance.  
  
## 10. Connections  
  
### What is the Connections metric?  
Every open connection to your database consumes resources, typically around 1MB of RAM. It's vital to manage your connection pool effectively. Uncontrolled connections can exhaust RAM and bring a database to its knees.  
  
### Best Practices  
For applications running in containerized environments like Kubernetes, where many pods can spin up, it's easy to create a connection storm. I typically recommend setting these two connection string options in your driver:  
  
- **maxIdleTimeMS=60000:** Closes connections that have been idle for 60 seconds, preventing unused connections from lingering  
- **maxPoolSize:** Limits the number of connections per application instance. This setting is critical, but there's no single magic number—it truly depends on your application's workload and the infrastructure it runs on  
  
### Sizing Guidelines  
For a microservice in a small pod (1-2 CPU cores), a conservative value like `maxPoolSize=5` is an excellent starting point. However, if you have a monolithic application on a large 16-core VM, the default of 100 might be a perfectly reasonable choice to support the application's concurrency.  
  
### Calculating Total Connections  
