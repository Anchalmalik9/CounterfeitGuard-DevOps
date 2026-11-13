// ---------------------------------------------------------------------------
// CounterfeitGuard – CI/CD pipeline
//
//   GitHub ──► Jenkins EC2 ──(docker build + test)──► image ──(ssh, private VPC IP)──► App EC2
//
// Runs on the Jenkins server created by Terraform. Terraform also writes:
//   /var/lib/jenkins/deploy.env        APP_HOST (private IP), APP_USER, APP_PUBLIC_URL, APP_DIR
//   /var/lib/jenkins/.ssh/deploy_key   SSH key that is authorised on the App server
// so no credentials have to be typed into Jenkins by hand.
// ---------------------------------------------------------------------------
pipeline {
    agent any

    options {
        timestamps()
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '15'))
        timeout(time: 30, unit: 'MINUTES')
    }

    // Check GitHub for new commits every ~5 minutes.
    // (Optionally add a GitHub webhook to http://<jenkins-ip>:8080/github-webhook/ for instant builds.)
    triggers {
        pollSCM('H/5 * * * *')
    }

    environment {
        IMAGE_NAME      = 'counterfeit-guard'
        IMAGE_TAG       = "${env.BUILD_NUMBER}"
        DEPLOY_ENV_FILE = '/var/lib/jenkins/deploy.env'
        SSH_KEY         = '/var/lib/jenkins/.ssh/deploy_key'
        SSH_OPTS        = '-o StrictHostKeyChecking=accept-new -o ConnectTimeout=15'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'git log -1 --pretty="format:Commit %h by %an: %s"'
            }
        }

        stage('Pre-flight') {
            steps {
                sh '''
                    set -e
                    test -f "$DEPLOY_ENV_FILE" || { echo "Missing $DEPLOY_ENV_FILE (created by Terraform user-data)"; exit 1; }
                    test -f "$SSH_KEY"         || { echo "Missing $SSH_KEY (created by Terraform user-data)"; exit 1; }
                    docker version --format 'Docker {{.Server.Version}}'
                '''
            }
        }

        stage('Test') {
            steps {
                // The "test" stage of the Dockerfile runs `manage.py check` + the whole test suite.
                sh 'docker build --target test -t ${IMAGE_NAME}:test-${IMAGE_TAG} .'
            }
        }

        stage('Build image') {
            steps {
                sh 'docker build --target runtime -t ${IMAGE_NAME}:${IMAGE_TAG} -t ${IMAGE_NAME}:latest .'
            }
        }

        stage('Ship to app server') {
            steps {
                sh '''
                    set -e
                    . "$DEPLOY_ENV_FILE"
                    TARGET="$APP_USER@$APP_HOST"

                    echo "Transferring image ${IMAGE_NAME}:${IMAGE_TAG} to $APP_HOST ..."
                    docker save ${IMAGE_NAME}:${IMAGE_TAG} | gzip | \
                        ssh -i "$SSH_KEY" $SSH_OPTS "$TARGET" 'gunzip | docker load'

                    echo "Copying compose + nginx config ..."
                    ssh -i "$SSH_KEY" $SSH_OPTS "$TARGET" "mkdir -p $APP_DIR/nginx"
                    scp -i "$SSH_KEY" $SSH_OPTS docker-compose.yml "$TARGET:$APP_DIR/docker-compose.yml"
                    scp -i "$SSH_KEY" $SSH_OPTS nginx/nginx.conf   "$TARGET:$APP_DIR/nginx/nginx.conf"
                '''
            }
        }

        stage('Deploy') {
            steps {
                sh '''
                    set -e
                    . "$DEPLOY_ENV_FILE"
                    ssh -i "$SSH_KEY" $SSH_OPTS "$APP_USER@$APP_HOST" "
                        set -e
                        cd $APP_DIR
                        docker tag ${IMAGE_NAME}:${IMAGE_TAG} ${IMAGE_NAME}:latest
                        APP_IMAGE=${IMAGE_NAME}:${IMAGE_TAG} docker compose up -d --no-build --remove-orphans
                        docker compose ps
                        docker image prune -f >/dev/null
                    "
                '''
            }
        }

        stage('Smoke test') {
            steps {
                sh '''
                    set -e
                    . "$DEPLOY_ENV_FILE"
                    echo "Checking $APP_PUBLIC_URL/health/ ..."
                    for i in $(seq 1 20); do
                        if curl -fsS "$APP_PUBLIC_URL/health/"; then
                            echo ""
                            echo "Deployment healthy: $APP_PUBLIC_URL"
                            exit 0
                        fi
                        sleep 6
                    done
                    echo "Health check failed – recent web logs:"
                    ssh -i "$SSH_KEY" $SSH_OPTS "$APP_USER@$APP_HOST" "cd $APP_DIR && docker compose logs --tail=80 web"
                    exit 1
                '''
            }
        }
    }

    post {
        always {
            sh 'docker image rm ${IMAGE_NAME}:test-${IMAGE_TAG} >/dev/null 2>&1 || true'
            sh 'docker image prune -f >/dev/null 2>&1 || true'
        }
        success {
            echo "✅ Build #${env.BUILD_NUMBER} deployed successfully."
        }
        failure {
            echo "❌ Build #${env.BUILD_NUMBER} failed – see the stage logs above."
        }
    }
}
