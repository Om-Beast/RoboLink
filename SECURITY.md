# Security

This project controls a simulator only. Do not attach the public API to physical actuators. Report a security problem privately to the repository owner using GitHub's private vulnerability reporting if enabled; otherwise request a private contact channel without publishing exploit details.

Public session identifiers are random capability tokens. Treat a session URL as sensitive while active. The gateway avoids access logs containing them. Configure exact ALLOWED_ORIGINS, HTTPS and one process. The ROS engineering bridge binds to loopback and is not intended for publication. Request bodies, command concurrency, history, sessions and benchmark work are bounded. Place public deployment behind provider edge limits for production-scale exposure.
