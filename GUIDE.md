# Assignment 3 – Step-by-step guide (Jenkins CI/CD on AWS EC2)

## 0. What's in this repo
- app/        Flask + PostgreSQL "Notes App", Dockerfile
- tests/      Selenium (pytest) tests, Dockerfile, run_tests.sh
- Jenkinsfile Declarative pipeline (Lint -> Build -> Deploy -> Selenium -> Email)

## 1. Push to GitHub
    cd devops-assignment3
    git init && git add . && git commit -m "Initial commit"
    git branch -M main
    git remote add origin https://github.com/<you>/<repo>.git
    git push -u origin main

## 2. Launch EC2
- Ubuntu 22.04/24.04, **t3.small or larger** (t2.micro runs out of RAM; if you must use it, add 2 GB swap).
- Security group inbound: 22 (SSH, your IP), 8080 (Jenkins, anywhere so GitHub can reach it), 5000 (app).
- Elastic IP recommended so the webhook URL doesn't change on reboot.

## 3. Install Docker + Jenkins (SSH into EC2)
    sudo apt update && sudo apt install -y docker.io curl fontconfig openjdk-17-jre
    sudo systemctl enable --now docker

    # Jenkins: follow https://www.jenkins.io/doc/book/installing/linux/#debianubuntu
    # (repo key/URL can change, so copy the current commands from that page)
    sudo apt install -y jenkins

    sudo usermod -aG docker jenkins
    sudo systemctl restart jenkins
    sudo cat /var/lib/jenkins/secrets/initialAdminPassword

Open http://<EC2-IP>:8080, paste the password, install suggested plugins, create admin.
Verify: `sudo -u jenkins docker ps` must work.

## 4. Plugins (Manage Jenkins -> Plugins)
Git, GitHub, Pipeline, Docker Pipeline, Email Extension (emailext), JUnit.

## 5. Email setup (Gmail example)
1. Google account -> enable 2-Step Verification -> create an **App Password**.
2. Manage Jenkins -> Credentials -> Global -> Add: Username with password
   (your gmail + app password), ID `gmail-smtp`.
3. Manage Jenkins -> System -> **Extended E-mail Notification**:
   SMTP server `smtp.gmail.com`, port `465`, tick *Use SSL*, select the credential.
   Default content type: HTML.
4. Same page -> **E-mail Notification** (optional): same SMTP settings; use "Test configuration".
5. Edit `RECIPIENTS` in the Jenkinsfile.

## 6. Create the pipeline job
New Item -> Pipeline -> Pipeline script from SCM -> Git -> repo URL, branch `*/main`,
Script Path `Jenkinsfile`. Tick **GitHub hook trigger for GITScm polling**.
Run once manually (Build Now) to register the trigger.

## 7. GitHub webhook
Repo -> Settings -> Webhooks -> Add webhook:
- Payload URL: `http://<EC2-IP>:8080/github-webhook/`  (trailing slash matters)
- Content type: application/json; event: Just the push event.
Check for the green tick under "Recent Deliveries".
Then change any file, push, and watch Jenkins start by itself.

## 8. Screenshots to put in the report
1. EC2 instance + security group
2. Jenkins dashboard / installed plugins
3. GitHub repo + webhook (green tick)
4. Job config (SCM + webhook trigger)
5. Stage View showing all 5 stages green
6. Console output: lint report, build OK, `docker ps` (both containers), /health JSON
7. Browser showing the app at http://<EC2-IP>:5000
8. Test Result (JUnit) page + archived artifacts (report.xml)
9. Email received (success) with attachment, and a failure email
   (to get a failure: temporarily break a test assertion, push, revert)
10. Webhook-triggered build ("Started by GitHub push")

## 9. Report outline
1. Introduction & objective   2. Application description (Notes App, Flask, PostgreSQL, tables, routes)
3. Architecture diagram (GitHub -> webhook -> Jenkins on EC2 -> Docker: app, db, selenium)
4. Environment setup (steps 2-5)   5. Pipeline stages explained (one section each, with screenshots)
6. Webhook setup   7. Email notification   8. Results   9. Challenges   10. Conclusion
Appendix: Jenkinsfile, Dockerfiles, test script.

## Troubleshooting
- `permission denied ... docker.sock` -> jenkins user not in docker group / Jenkins not restarted.
- Webhook shows timeout -> port 8080 not open in security group.
- Email fails -> use the Gmail App Password, not your normal password.
- Tests can't reach app -> both containers must be on network `cicd-net`.
