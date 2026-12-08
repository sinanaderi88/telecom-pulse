# Environment Setup

## 1. Development Environment

TelecomPulse is developed and tested in an Ubuntu virtual machine running on Oracle VirtualBox.

The development environment has the following configuration:

| Component | Configuration |
|---|---|
| Operating System | Ubuntu 24.04.4 LTS |
| Virtualization | Oracle VirtualBox |
| Python | 3.12.3 |
| CPU | 4 virtual CPUs |
| RAM | 7.8 GiB |
| Swap | 4 GiB |
| Database | ClickHouse 26.11.8.18 |

## 2. Project Location

The project is located at:

`~/bigdata-lab/telecom-pulse`

## 3. Project Structure

```text
telecom-pulse/
├── dags/
├── data/
│   ├── bronze/
│   ├── silver/
│   └── gold/
├── dbt-venv/
├── docs/
├── notebooks/
├── sql/
│   ├── bronze/
│   ├── silver/
│   └── gold/
├── src/
│   ├── bronze/
│   ├── silver/
│   └── gold/
└── telecom_pulse/
```

The project separates data files, Python source code, SQL scripts, Airflow DAGs, documentation, and dbt configuration.

## 4. Python Virtual Environment

A dedicated Python virtual environment was created for dbt to keep its dependencies isolated from other Python-based tools.

The environment is located at:

`~/bigdata-lab/telecom-pulse/dbt-venv`

To activate the environment:

```bash
cd ~/bigdata-lab/telecom-pulse
source dbt-venv/bin/activate
```

## 5. Resource Considerations

The project runs on a single virtual machine with 4 virtual CPUs and approximately 7.8 GiB of RAM.

Data exploration and processing are designed with these resource constraints in mind.

## 6. Environment Status

The Ubuntu development environment is ready for the project.

ClickHouse installation and configuration, as well as dbt setup and integration, are documented separately.
