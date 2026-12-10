pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
    }

    triggers {
        githubPush()   // fired by the GitHub webhook
    }

    environment {
        APP_IMAGE    = 'notes-app:latest'
        TEST_IMAGE   = 'notes-selenium-tests:latest'
        NETWORK      = 'cicd-net'
        DB_CONTAINER = 'notes-db'
        APP_CONTAINER = 'notes-app'
        RECIPIENTS   = 'sayedrazi121618@gmail.com'   // <-- change me
    }

    stages {

        stage('Code Linting') {
            steps {
                checkout scm
                sh '''
                    mkdir -p reports
                    # 1) Hard fail on syntax errors / undefined names
                    docker run --rm -v "$PWD":/src:ro -w /src python:3.11-slim sh -c \
                      "pip install -q flake8 && flake8 app tests --select=E9,F63,F7,F82 --show-source"
                    # 2) Full style report (PEP8 etc.), saved but non-blocking
                    docker run --rm -v "$PWD":/src:ro -v "$PWD/reports":/reports -w /src python:3.11-slim sh -c \
                      "pip install -q flake8 && flake8 app tests --max-line-length=120 --count --statistics --exit-zero --output-file=/reports/flake8-report.txt; chmod a+rw /reports/*"
                    echo "===== LINT REPORT ====="
                    cat reports/flake8-report.txt
                '''
            }
        }

        stage('Code Build') {
            steps {
                sh '''
                    docker run --rm -v "$PWD":/src:ro -w /src python:3.11-slim sh -c \
                      "pip install -r app/requirements.txt && pip check && \
                       python -c \\"import ast,glob; [ast.parse(open(f).read()) for f in glob.glob('app/*.py')]; print('Build OK')\\""
                '''
            }
        }

        stage('Containerized Deployment') {
            steps {
                sh '''
                    docker network inspect $NETWORK >/dev/null 2>&1 || docker network create $NETWORK
                    docker rm -f $APP_CONTAINER $DB_CONTAINER 2>/dev/null || true

                    # Application image
                    docker build -t $APP_IMAGE app

                    # Database container
                    docker run -d --name $DB_CONTAINER --network $NETWORK --restart unless-stopped \
                      -e POSTGRES_DB=notesdb -e POSTGRES_USER=notes -e POSTGRES_PASSWORD=notes123 \
                      -v notes-db-data:/var/lib/postgresql/data postgres:16-alpine

                    # Application container (talks to DB by container name)
                    docker run -d --name $APP_CONTAINER --network $NETWORK --restart unless-stopped \
                      -p 5000:5000 -e DB_HOST=$DB_CONTAINER -e DB_NAME=notesdb \
                      -e DB_USER=notes -e DB_PASSWORD=notes123 $APP_IMAGE

                    # Verify app is reachable on port 5000 and can reach the DB
                    for i in $(seq 1 30); do
                      curl -fs http://localhost:5000/health && break
                      sleep 2
                    done
                    curl -fsS http://localhost:5000/health
                '''
            }
        }

        stage('Selenium Testing') {
            steps {
                sh '''
                    mkdir -p reports
                    rm -f reports/report.xml
                    docker build -t $TEST_IMAGE tests
                    docker run --rm --network $NETWORK --shm-size=1g \
                      -e APP_URL=http://$APP_CONTAINER:5000 \
                      -v "$PWD/reports":/reports $TEST_IMAGE
                '''
            }
        }
    }

    post {
        always {
            // Make sure a report exists so the email attachment is always present
            sh 'mkdir -p reports; [ -f reports/report.xml ] || echo "<testsuites/>" > reports/report.xml'
            junit allowEmptyResults: true, testResults: 'reports/report.xml'
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true

            // Stage 5: Email notification (success AND failure)
            emailext(
                to: "${env.RECIPIENTS}",
                subject: "Jenkins Build #${env.BUILD_NUMBER} - ${currentBuild.currentResult}",
                mimeType: 'text/html',
                body: """
                    <h3>CI/CD Pipeline Notification</h3>
                    <p><b>Build Number:</b> ${env.BUILD_NUMBER}</p>
                    <p><b>Status:</b> ${currentBuild.currentResult}</p>
                    <p><b>Build URL:</b> <a href="${env.BUILD_URL}">${env.BUILD_URL}</a></p>
                    <p>The Selenium JUnit report (report.xml) is attached.</p>
                """,
                attachmentsPattern: 'reports/report.xml'
            )
        }
        failure {
            sh 'docker logs $APP_CONTAINER --tail 50 || true'
        }
    }
}
