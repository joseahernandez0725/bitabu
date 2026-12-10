CREATE RANGE INDEX `commit_sha` FOR (n:`Commit`) ON (n.`sha`);
CREATE FULLTEXT INDEX `commit_subject` FOR (n:`Commit`) ON EACH [n.`subject`] OPTIONS {indexConfig: {`fulltext.analyzer`: 'standard-no-stop-words',`fulltext.eventually_consistent`: false}};
CREATE RANGE INDEX `entry_id` FOR (n:`Entry`) ON (n.`id`);
CREATE RANGE INDEX `file_path` FOR (n:`File`) ON (n.`path`);
CREATE RANGE INDEX `machine_name` FOR (n:`Machine`) ON (n.`name`);
CREATE RANGE INDEX `person_email` FOR (n:`Person`) ON (n.`email`);
CREATE RANGE INDEX `requirement_key` FOR (n:`Requirement`) ON (n.`key`);
CREATE RANGE INDEX `spec_name` FOR (n:`Spec`) ON (n.`name`);
CREATE RANGE INDEX `task_key` FOR (n:`Task`) ON (n.`key`);
