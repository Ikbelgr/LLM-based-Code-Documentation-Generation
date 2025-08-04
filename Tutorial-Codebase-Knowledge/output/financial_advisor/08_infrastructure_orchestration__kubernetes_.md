# Chapter 8: Infrastructure Orchestration (Kubernetes)

Welcome back! In [Chapter 7: Data Preparation Pipeline (Bronze/Silver Layers)](07_data_preparation_pipeline__bronze_silver_layers_.md), we saw how our system takes raw data from the Kafka "post office" and prepares it in our "kitchen prep station" (using Spark and ADLS) into clean, usable information.

Now, we have all these different parts:
*   A web page for users ([Chapter 1: User Interface & Initial Profiling](01_user_interface___initial_profiling.md))
*   A risk calculator ([Chapter 2: Risk Aversion Estimator](02_risk_aversion_estimator.md))
*   A chatbot brain ([Chapter 3: Customer Profiling Agent (LLM Core)](03_customer_profiling_agent__llm_core_.md))
*   A data collector ([Chapter 4: Data Collection Service](04_data_collection_service.md))
*   Web scrapers ([Chapter 5: Web Scraping Modules](05_web_scraping_modules.md))
*   A data post office ([Chapter 6: Asynchronous Data Flow (Kafka)](06_asynchronous_data_flow__kafka_.md))
*   A data prep kitchen ([Chapter 7: Data Preparation Pipeline (Bronze/Silver Layers)](07_data_preparation_pipeline__bronze_silver_layers_.md))

That's a lot of different services! How do we run all these pieces together smoothly? How do we make sure they can talk to each other? What happens if one service gets overloaded and we need more copies of it? How do we update a service without shutting everything down?

## What's the Big Idea? Managing the Application Factory

Imagine our entire `financial-advisor` application is like a big factory built on a huge industrial estate. Each service (UI, Data Collection, Kafka, etc.) is a different building or machine in the factory.

Running this factory efficiently requires careful planning and management:
*   Where does each machine (service) go?
*   How many copies of each machine do we need?
*   How do machines connect to send parts (data) between them?
*   How do we provide instructions (configuration) to each machine?
*   How do we schedule regular tasks (like starting the data scrapers every hour)?
*   How do we replace or upgrade a machine without stopping the whole production line?

Doing this manually for a complex factory would be a nightmare! We need an **orchestrator** – a master planner and manager for our industrial estate. In the world of modern software, a very popular orchestrator is **Kubernetes**.

**Use Case:** We need a reliable way to deploy, run, connect, and manage all the different microservices of our `financial-advisor` application (like the Data Collection service and the Kafka message broker) within a computing cluster (our industrial estate).

## Meet Kubernetes: The Estate Manager

Kubernetes (often shortened to "K8s") is like the manager of our industrial estate. We don't tell Kubernetes *how* to do its job step-by-step. Instead, we give it a detailed **blueprint** or **instruction manual** describing *what* we want the factory to look like. We say:

*   "We need 2 copies of the Data Collection machine running this specific software version."
*   "These Data Collection machines need access to the instructions in this configuration file."
*   "There should be a signpost labeled 'data-collection-service' pointing to these machines so others can find them."
*   "We need the Kafka message broker running with these specific settings."
*   "Every 5 minutes, run a small task that tells the Data Collection machine to start scraping bond data."

Kubernetes then reads these blueprints and works tirelessly behind the scenes to make the real factory match the description. It automatically starts machines, connects them, restarts them if they fail, and manages updates.

## Key Kubernetes Concepts: The Blueprints

Our blueprints for Kubernetes are written in configuration files, usually in a format called YAML. These files define different types of **objects** that Kubernetes understands. Here are the most important ones for our project:

1.  **Pods:** Think of a Pod as the smallest unit, like a single workspace containing one or more tightly coupled machines (containers). Usually, one Pod runs one instance of our microservice (e.g., one Data Collection service container). Kubernetes manages Pods, not containers directly.
    *   *Analogy:* A specific workbench set up to do one job (e.g., run the Data Collection code).

2.  **Deployments:** This blueprint tells Kubernetes how to manage a set of identical Pods. It specifies:
    *   What container image (the software package) to run in the Pods.
    *   How many copies (replicas) of the Pod should be running.
    *   How to update the Pods to a new software version (e.g., rolling updates).
    *   *Analogy:* The master plan for a specific type of workbench – specifying the tools needed, how many benches to set up, and how to replace tools without stopping work.

3.  **Services:** Pods can come and go (e.g., during updates or failures). A Service provides a stable network address (like a fixed phone number or a signpost) for a set of Pods. Other Pods can connect to the Service, and Kubernetes routes the connection to one of lounging healthy Pods managed by the linked Deployment.
    *   *Analogy:* A permanent signpost ("Data Collection Dept.") that always points to the currently active workbenches, even if individual benches are replaced.

4.  **ConfigMaps:** These store configuration data (like settings, URLs, parameters) as key-value pairs. Pods can then load this data, often as environment variables or files. This keeps configuration separate from the application code.
    *   *Analogy:* An instruction manual or settings sheet posted near a workbench, separate from the workbench's core tools.

5.  **Secrets:** Similar to ConfigMaps, but specifically designed for sensitive data like passwords, API keys, or database credentials. Kubernetes stores them more securely.
    *   *Analogy:* A locked box containing the keys or secret codes needed for a specific workbench.

6.  **CronJobs:** This blueprint defines tasks that should run on a schedule (like every minute, hour, or day). Kubernetes ensures these tasks are executed at the specified times.
    *   *Analogy:* An automated timer or alarm clock that triggers a specific action (like starting a machine) periodically.

These objects, defined in YAML files, form the complete instruction manual for setting up and running our entire `financial-advisor` application factory on the Kubernetes estate.

## Example: Blueprint for the Data Collection Service

Let's look at how we use these blueprints for our [Data Collection Service](04_data_collection_service.md). We need to tell Kubernetes:
*   How to run the service itself (Deployment).
*   How other services can find it (Service).
*   Where it gets its settings like the Kafka address (ConfigMap).
*   How to automatically trigger its data scraping tasks (CronJob).

We have YAML files in `infrastructure/aks/data-collection/` and `infrastructure/minikube/data-collection/` that define these. Let's look at simplified versions.

**1. The Configuration (ConfigMap)**

First, we define the settings the service needs.

```yaml
# Simplified from data-collection-config.yml
apiVersion: v1
kind: ConfigMap
metadata:
  name: data-collection-config # Name for this config set
data:
  # Key-value pairs: Setting Name: Setting Value
  KAFKA_TOPIC_NAME: "financial_data_topic"
  KAFKA_SERVER: "my-cluster-kafka-bootstrap.kafka.svc.cluster.local" # Internal Kafka address
  KAFKA_PORT: "9092"
```

*   `kind: ConfigMap`: Tells Kubernetes this is a blueprint for configuration data.
*   `metadata.name`: Gives this set of configurations a unique name.
*   `data`: Contains the actual configuration settings as key-value pairs. Our Data Collection code will read these (as environment variables) to know which Kafka topic and server to use.

**2. The Deployment**

Next, we define how to run the Data Collection service instances (Pods).

```yaml
# Simplified from data-collection-deployment.yml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: data-collection # Name for this deployment
spec:
  replicas: 2 # Run 2 identical copies (Pods) of the service
  selector:
    matchLabels:
      app: data-collection # Selects Pods with this label
  template: # Blueprint for the Pods
    metadata:
      labels:
        app: data-collection # Give the Pods this label
    spec:
      containers:
      - name: data-collection # Name of the container inside the Pod
        image: docker.io/hamzalandolsi/data_collection:latest # The Docker image to run
        ports:
          - containerPort: 8000 # The port the application listens on inside the container
        env: # Inject environment variables from ConfigMap
          - name: KAFKA_TOPIC_NAME
            valueFrom:
              configMapKeyRef:
                name: data-collection-config # Use our ConfigMap
                key: KAFKA_TOPIC_NAME # Get the value for this key
          # ... (similar for KAFKA_SERVER and KAFKA_PORT) ...
        resources: # Optional: Limit CPU/Memory usage
          limits:
            memory: "1Gi" # Max 1 Gibibyte of RAM
            cpu: "1"      # Max 1 CPU core
```

*   `kind: Deployment`: Defines how to run and manage stateless applications.
*   `spec.replicas: 2`: We want two identical Pods running the service for reliability.
*   `spec.template.spec.containers`: Defines the container(s) to run in each Pod.
*   `image`: Specifies the Docker image containing our compiled Data Collection service code.
*   `ports.containerPort`: Tells Kubernetes the application inside listens on port 8000.
*   `env`: This is how we link the ConfigMap. We tell Kubernetes to create environment variables inside the container (`KAFKA_TOPIC_NAME`, etc.) and populate their values from the keys in our `data-collection-config` ConfigMap.
*   `resources`: Helps Kubernetes manage resources on the estate efficiently.

**Input:** The `data-collection-deployment.yml` file.
**Output (What Kubernetes Does):** Kubernetes reads this, pulls the specified Docker image, creates two Pods, runs the container in each, injects the environment variables from the ConfigMap, and ensures two Pods are always running.

**3. The Service (Networking)**

Now, we need a way for other services to reliably connect to *one* of the two running Data Collection Pods.

```yaml
# Simplified from data-collection-service.yml
apiVersion: v1
kind: Service
metadata:
  name: data-collection # The stable network name for this service
spec:
  type: ClusterIP # Only reachable inside the Kubernetes cluster
  ports:
    - port: 80 # The port the Service will listen on
      targetPort: 8000 # Route traffic to port 8000 on the Pods
  selector:
    app: data-collection # Route traffic to Pods with this label
```

*   `kind: Service`: Defines a network access point.
*   `metadata.name: data-collection`: This creates a stable internal DNS name (`data-collection.default.svc.cluster.local`). Other services can simply use `http://data-collection` to reach this service.
*   `spec.type: ClusterIP`: Makes the service reachable only from *within* the Kubernetes cluster.
*   `spec.ports`: Maps the service's port (80) to the `containerPort` (8000) defined in the Pods.
*   `spec.selector`: Tells the Service to route traffic to any Pod labeled `app: data-collection` (which matches the Pods created by our Deployment).

**Input:** The `data-collection-service.yml` file.
**Output (What Kubernetes Does):** Kubernetes sets up internal networking so that any request sent to `http://data-collection:80` inside the cluster gets automatically routed to port 8000 on one of the healthy Data Collection Pods.

**4. The Scheduled Trigger (CronJob)**

Finally, let's automatically trigger the bond data scraping endpoint every few minutes.

```yaml
# Simplified from endpoint-trigger-bonds.yml (CronJob)
apiVersion: batch/v1
kind: CronJob
metadata:
  name: trigger-bonds # Name for this scheduled task
spec:
  schedule: "*/5 * * * *" # Run every 5 minutes (Cron syntax)
  jobTemplate: # Defines the job to run
    spec:
      template:
        spec:
          containers:
          - name: trigger-curl # Name of the temporary container
            image: curlimages/curl:latest # Use a simple image with 'curl' tool
            command: ["/bin/sh", "-c"] # Command to run
            args:
            - | # The script to execute:
              ENDPOINT="http://data-collection:80/bonds/scrape-and-send/bonds/"
              echo "Hitting $ENDPOINT"
              curl -X POST "$ENDPOINT" # Make a POST request to the service endpoint
          restartPolicy: OnFailure # If the curl command fails, don't retry immediately
```

*   `kind: CronJob`: Defines a scheduled task.
*   `spec.schedule`: Specifies when to run the job using standard Cron syntax ("minute hour day-of-month month day-of-week"). `*/5 * * * *` means "every 5 minutes".
*   `spec.jobTemplate`: Describes the temporary Pod that will be created to run the task.
*   `image: curlimages/curl:latest`: We use a minimal container image that just contains the `curl` command-line tool, which can make web requests.
*   `args`: Contains the shell command to execute. It makes a `POST` request to the internal URL of our Data Collection Service (`http://data-collection:80`) targeting the specific endpoint `/bonds/scrape-and-send/bonds/`.

**Input:** The `endpoint-trigger-bonds.yml` file.
**Output (What Kubernetes Does):** Kubernetes ensures that every 5 minutes, it starts a temporary Pod running the `curl` image. This Pod executes the `curl` command to send a POST request to our Data Collection Service, triggering the bond scraping process. The temporary Pod is then cleaned up.

## Under the Hood: Applying the Blueprints

How does Kubernetes use these YAML files?

1.  **User Command:** You use the Kubernetes command-line tool, `kubectl`, to apply the blueprint files: `kubectl apply -f data-collection-deployment.yml`.
2.  **API Server:** `kubectl` sends the contents of the YAML file to the Kubernetes API Server (the central control point).
3.  **Controller Manager:** The API Server validates the blueprint and stores the desired state. Various controllers (like the Deployment controller, Service controller, CronJob controller) watch for changes.
4.  **Making it Real:**
    *   The Deployment controller sees the desired state (2 replicas) and creates the necessary Pods.
    *   The Service controller sets up the internal networking rules based on the Service definition.
    *   The CronJob controller notes the schedule and triggers jobs accordingly.
5.  **Scheduler:** When new Pods need to be created, the Scheduler decides which physical machine (Node) in the cluster has enough resources to run them.
6.  **Kubelet:** An agent called Kubelet running on each Node receives instructions to start the specified containers (pulling the image, mounting volumes, setting environment variables).

```mermaid
sequenceDiagram
    participant U as User
    participant KCTL as kubectl
    participant KAPI as Kubernetes API Server
    participant KCM as Kubernetes Controller Manager
    participant Sched as Scheduler
    participant Node as Cluster Node (with Kubelet)

    U->>KCTL: kubectl apply -f deployment.yml
    KCTL->>KAPI: Send Deployment definition
    KAPI->>KAPI: Store desired state (e.g., 2 replicas)
    KCM->>KAPI: Watch for Deployment changes
    KCM->>KAPI: Create Pod definitions based on Deployment
    KAPI->>Sched: Request scheduling for new Pods
    Sched->>Sched: Choose best Node
    Sched->>KAPI: Assign Pods to Node
    KAPI->>Node: Instruct Kubelet to start Pod containers
    Node->>Node: Kubelet pulls image, starts container(s)
```

This continuous loop ensures the actual state of the factory always tries to match the blueprint we provided.

## AKS vs. Minikube: Different Estates, Same Manager

Our project includes configuration files for two types of Kubernetes environments:

*   **AKS (Azure Kubernetes Service):** A managed Kubernetes service provided by Microsoft Azure (a large, professional industrial estate in the cloud). Files are in `infrastructure/aks/`.
*   **Minikube:** A tool for running a small, single-node Kubernetes cluster locally on your own computer (like a mini-factory setup in your garage for testing). Files are in `infrastructure/minikube/`.

The great thing about Kubernetes is that the *core concepts and blueprint files (YAMLs)* are largely the same for both! We use Deployments, Services, ConfigMaps, etc., in both environments.

Minor differences might exist, for example:
*   **Resource Limits:** We might allocate more memory/CPU in AKS than in Minikube (compare `resources` in `*-deployment.yml` files).
*   **External Access:** For Kafka, AKS uses a `LoadBalancer` Service type to get a public IP, while Minikube might use `NodePort`.
*   **Storage:** AKS can connect to robust cloud storage like ADLS more easily, while Minikube might use local storage.
*   **Kafka Setup:** Deploying Kafka itself (using Strimzi, as shown in `infrastructure/aks/kafka/`) is more complex in a full cluster like AKS compared to potentially simpler setups for local testing.

However, the way we define *our application services* (Data Collection, Feature Selection/Consumer) remains consistent, demonstrating the power of Kubernetes as a portable orchestration standard.

## Conclusion

Congratulations! You've reached the end of our technical deep dive into the `financial-advisor` project. In this chapter, we learned about **Infrastructure Orchestration using Kubernetes**.

We saw that:
*   Running multiple microservices together requires management (orchestration).
*   **Kubernetes** acts as the "estate manager" for our application factory.
*   We provide **blueprints** (YAML files) describing the desired state using objects like **Deployments, Services, ConfigMaps, Secrets, and CronJobs**.
*   Kubernetes works automatically to ensure the running system matches these blueprints.
*   These blueprints define how our services (Data Collection, Kafka, etc.) are deployed, configured, networked, and scheduled.
*   The same core Kubernetes concepts apply whether running locally (Minikube) or in the cloud (AKS).

Kubernetes provides the robust foundation needed to run our complex, multi-service `financial-advisor` application reliably and scalably. It's the instruction manual for assembling and operating the entire factory!

This concludes the main technical chapters outlining the core components of the `financial-advisor` project. You've journeyed from the user interface all the way down to the infrastructure that runs it all!

---

Generated by [AI Codebase Knowledge Builder](https://github.com/The-Pocket/Tutorial-Codebase-Knowledge)