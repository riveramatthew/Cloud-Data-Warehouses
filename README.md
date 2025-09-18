# Sparkify Data Warehouse ETL Pipeline

## Project Overview

This project builds an ETL pipeline for Sparkify, a music streaming startup that has grown their user base and song database and wants to move their processes and data onto the cloud. The data resides in S3 as JSON logs on user activity and JSON metadata on songs in their app.

As their data engineer, I built an ETL pipeline that extracts data from S3, stages it in Redshift, and transforms it into a set of dimensional tables for their analytics team to continue finding insights into what songs their users are listening to.

## Business Context

### Sparkify's Analytical Goals

Sparkify needs to understand:
- **User behavior patterns**: When and how users interact with the platform
- **Music preferences**: Which songs, artists, and genres are most popular
- **User engagement**: How different user segments (free vs paid) use the service
- **Platform optimization**: Peak usage times and geographic distribution
- **Content strategy**: What music content drives the most engagement

### Database Purpose

This data warehouse enables Sparkify's analytics team to:
- Generate business intelligence reports on user engagement
- Optimize content recommendations
- Understand user churn and retention patterns
- Make data-driven decisions for platform improvements
- Track key performance indicators (KPIs) for business growth

## Database Schema Design

### Star Schema Architecture

I implemented a **star schema** optimized for online analytical processing (OLAP) queries on song play analysis. This design provides:

- **Fast query performance** through denormalized dimension tables
- **Simplified joins** between fact and dimension tables
- **Intuitive structure** for business users and analysts
- **Scalable design** that can handle growing data volumes

### Schema Tables

#### Fact Table
- **`songplays`**: Records in event data associated with song plays (page = 'NextSong')
  - `songplay_id`, `start_time`, `user_id`, `level`, `song_id`, `artist_id`, `session_id`, `location`, `user_agent`
  - **Distribution Strategy**: DISTKEY on `user_id` to co-locate related user data
  - **Sort Key**: `start_time` for time-based query optimization

#### Dimension Tables
- **`users`**: Users in the app
  - `user_id`, `first_name`, `last_name`, `gender`, `level`
  - **Distribution Strategy**: DISTSTYLE ALL (small table, replicated to all nodes)

- **`songs`**: Songs in music database
  - `song_id`, `title`, `artist_id`, `year`, `duration`
  - **Distribution Strategy**: DISTSTYLE ALL (reference table for joins)

- **`artists`**: Artists in music database
  - `artist_id`, `name`, `location`, `latitude`, `longitude`
  - **Distribution Strategy**: DISTSTYLE ALL (reference table for joins)

- **`time`**: Timestamps broken down into specific time units
  - `start_time`, `hour`, `day`, `week`, `month`, `year`, `weekday`
  - **Distribution Strategy**: DISTSTYLE ALL (enables efficient time-based analysis)
  - **Sort Key**: `start_time` for chronological queries

### Staging Tables

- **`staging_events`**: Raw event data from S3 log files
- **`staging_songs`**: Raw song metadata from S3 song files

These staging tables provide data independence from source files and enable bulk processing.

## ETL Pipeline Design

### Pipeline Architecture

```
S3 Raw Data → Redshift Staging Tables → Dimensional Tables → Analytics
```

### ETL Process

1. **Extract**: Load raw JSON data from S3 into staging tables using COPY commands
2. **Transform**: Clean, filter, and transform data using SQL
3. **Load**: Insert processed data into star schema dimensional tables

### Key ETL Decisions

#### Data Quality Measures
- Filter events to only include 'NextSong' page actions for the fact table
- Handle NULL values appropriately in joins and transformations
- Convert Unix timestamps to proper TIMESTAMP format for time analysis
- Use LEFT JOIN to preserve all song play events, even when song metadata is missing

#### Performance Optimizations
- **Bulk Loading**: Use Redshift COPY command for efficient data loading from S3
- **Distribution Strategy**: 
  - Fact table distributed by `user_id` for user-centric queries
  - Dimension tables use DISTSTYLE ALL for efficient joins
- **Sort Keys**: Optimize for time-based queries with `start_time` sort keys
- **IDENTITY Columns**: Use Redshift IDENTITY for auto-incrementing primary keys

#### Data Transformation Logic
- **User Data**: Extract unique users from staging events, handling user level changes
- **Time Dimension**: Generate comprehensive time breakdown from timestamps
- **Song Matching**: JOIN staging events with song metadata on song title and artist name
- **Data Deduplication**: Use DISTINCT to handle duplicate records in dimensions

## Project Files

### Core ETL Scripts

- **`sql_queries.py`**: Contains