# Jira Webhook SMS Notifier

## Overview

This project is designed to automate the sending of SMS notifications to a list of recipients whenever specific events occur in a Jira project. It utilizes Jira's webhook feature to trigger an external Flask application, which then sends SMS messages to the specified recipients.

Supported SMS gateways:

- **Kavenegar** (default)
- **Faraz SMS** — official website [https://farazsms.com](https://farazsms.com), API docs [https://docs.farazsms.com](https://docs.farazsms.com)

The application is containerized using Docker for easy deployment and scalability.

## Prerequisites

- Docker installed on your machine
- A list of recipient phone numbers
- One of the following SMS accounts:
  - A Kavenegar account with an API key
  - A Faraz SMS account with an API key and sender line number ([https://farazsms.com](https://farazsms.com))

## Setup

1. **Clone the Repository:**

```bash
git clone https://github.com/mrbooshehri/jira_sms_gateway.git
cd jira_sms_gateway
```

2. **Build the Docker Image:**

```bash
docker build -t jira_sms_gateway .
```


3. **Prepare the Receptor File:**

   Create a text file named `receptors.txt` in the project directory. Each line should contain a phone number.

> Sample receptors.txt:
> ```
> Admin|John Lenon|09101234567
> PMO|David Lenz|09111234567
> Devops|Gary More|09121234567
> Support|Kurt Cobain|09131234567
> ```

4. **Configure environment variables:**

   Copy `.env.example` and set the gateway you want to use.

   **Kavenegar (default):**

```
docker run -p 5000:5000 \
-e SMS_GATEWAY=kavenegar \
-e KAVENEGAR_API_KEY=your_api_key \
-e SENDER_NUMBER=your_sender_number \
-e RECEPTOR_FILE_PATH=receptors.txt \
jira_sms_gateway
```

> Replace `your_api_key` and `your_sender_number` with your actual Kavenegar API key and sender number.

   **Faraz SMS:**

   Create an API key in the Faraz SMS panel, then run:

```
docker run -p 5000:5000 \
-e SMS_GATEWAY=farazsms \
-e FARAZSMS_API_KEY=your_farazsms_api_key \
-e FARAZSMS_LINE_NUMBER=your_line_number \
-e RECEPTOR_FILE_PATH=receptors.txt \
jira_sms_gateway
```

   Faraz SMS requests use the official API at `https://api.farazsms.com` with the `Api-Key` header.

   - Simple SMS is sent with `POST /ws/v1/sms/simple`.
   - To send pattern SMS instead, also set `FARAZSMS_PATTERN_CODE`. Pattern messages use `POST /ws/v1/sms/pattern` and pass Jira attributes such as `issue_key`, `summary`, `status`, `assignee`, `reporter`, `department`, and `message`. Create a matching pattern in the Faraz SMS panel first.

   Optional Faraz SMS variables:

   - `FARAZSMS_NUMBER_FORMAT` (default: `english`)
   - `FARAZSMS_BASE_URL` (default: `https://api.farazsms.com`)

## Usage

1. **Configure Jira Webhook:**

   In your Jira project, navigate to the webhook settings and create a new webhook. Set the URL to point to the endpoint your Flask application is listening on (e.g., `http://localhost:5000/webhook`).

2. **Trigger the Webhook:**

   Perform an action in Jira that triggers the webhook (e.g., create, update, or transition an issue). The Flask application will receive the webhook notification and send an SMS to each recipient listed in the `receptors.txt` file.

## Tests

```bash
pip install -r requirements.txt
python -m pytest
python -m unittest discover -s tests
```

## Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for any improvements or bug fixes.

## License

This project is licensed under the MIT License. See the `LICENSE` file for details.
