-- phpMyAdmin SQL Dump
-- version 5.2.1
-- https://www.phpmyadmin.net/
--
-- Hôte : 127.0.0.1
-- Généré le : mar. 19 mai 2026 à 01:57
-- Version du serveur : 10.4.32-MariaDB
-- Version de PHP : 8.2.12

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";


/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Base de données : `chatbot`
--

-- --------------------------------------------------------

--
-- Structure de la table `book`
--

CREATE TABLE `book` (
  `id` int(11) NOT NULL,
  `titre` varchar(50) DEFAULT NULL,
  `category` varchar(100) DEFAULT NULL,
  `disponible` tinyint(1) DEFAULT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `summary` TEXT DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Déchargement des données de la table `book`
--

INSERT INTO `book` (`id`, `titre`, `category`, `disponible`, `created_at`, `summary`) VALUES
(1, 'file.pdf', 'علوم الحاسوب', NULL, '2026-05-04 01:25:24', NULL),
(2, 'Chatbot_Tools_and_Techniques_v4.3.docx', 'علوم الحاسوب', NULL, '2026-05-14 23:33:25', NULL);

-- --------------------------------------------------------

--
-- Structure de la table `chunks`
--

CREATE TABLE `chunks` (
  `id` int(11) NOT NULL,
  `document_id` int(11) DEFAULT NULL,
  `content` text NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Déchargement des données de la table `chunks`
--

INSERT INTO `chunks` (`id`, `document_id`, `content`) VALUES
(1, 1, 'Using the experta library (or pyknow ), build a backward-chaining rule system for a tiny domain of your choosing. Instructions ES Debrief File Team Github link Link to repository: ..... Screenshots Include screeshots of at least one full test of your project Code structure Explain the main components of your code: files, classes and main functions used. New Knowledge Projects Expert Systems 1. Team can be composed of 1, 2 or 3 members 2. Code must be shared via a github repository link 3. Code m'),
(2, 1, 'ust be organized into files and classes and properly commented 4. Screenshot 2 tests of your system 5. To submit your work upload a PDF file containing the information shown bellow. NO OTHER Format of submission will be accepted. 1. first 2. second 3. third Explain in what way is building an Expert System different from the regular programming you learned in other classes. AI Disclaimer If you used an AI tool to build this project, explain how did you make sure not to be copying code without und'),
(3, 1, 'erstanding.'),
(4, 2, 'II.1 Introduction Academic libraries play a crucial role in tertiary education by providing valuable informational services. These services aim to provide library users with easy access to information that meets their daily educational needs. Librarians have limited capabilities in providing these services. Employees may not be able to work continuously and may experience fatigue, which creates a gap when they are unavailable. As a result, intelligent assistants must supplement their efforts in '),
(5, 2, 'providing library services. AI chatbots are an example of a modern intelligent assistant [1]. As technology develops, libraries look for new methods to include AI technology into their operations and services. Academic libraries can use this technology to improve knowledge management, information access, and process efficiency. They also offer customers personalized services and quick, effective answers to their questions. Information search, summarizing, tracking, collection organization, and k'),
(6, 2, 'nowledge discovery have all been updated and improved by AI chatbots technology [2]. In this chapter, we discuss how chatbots are built and what types of chatbots exist. We also look at what a typical architecture for a chatbot is made up of, and the tools or techniques used in the process of building a chatbot for a university library. The ultimate goal is to make it easier for students to receive information about the library and the services that the library provides through an efficient way '),
(7, 2, 'and an interactive way. II.2 Chatbot Overview Chatbots can be viewed as one of the recent developments within artificial intelligence, and have played a significant role in helping to enable interactions between humans and machines. This section provides a definition, historical background, and classification of chatbots. II.2.1 Definition The term \"chatbot\" has multiple definitions. Han defined the chatbot as: “An automated, yet personalized, conversation between software and human users” [3]. '),
(8, 2, 'Smutny and Schreiberova clarified it as: “a software tool that interacts with users on a certain topic or in a specific domain in a natural, conversational way using text and voice” [4]. A chatbot is also a computer program that uses text to act on a conversation. Chatbots, sometimes referred to as chatterbots or chatter robots, are software agents that mimic an entity typically a human equivalent with unclear or clearly defined characteristics with which the user can interact [5]. Every definit'),
(9, 2, 'ion agrees that a chatbot is a piece of software that uses artificial intelligence (AI) to speak and text with users [3]. II.2.2 Evolution of Chatbots While the expression \"chatbot\" may have become popular in recent times, the concept has been around as long as humans have been developing computer-mediated communication systems. Chatbots have a history as long as the 1960s when the first technology assistant was developed [6]. In 1966 at MIT, the first Chatbot was developed with the name “ELIZA”'),
(10, 2, ' by Weizenbaum. It uses rule-based programming, pattern recognition, and replacement to make conversations sound like they are with a real person. It was designed to simulate a psychotherapist and is used to investigate human-computer interaction and natural language processing [7]. After a few years, ELIZA was enhanced, and a new chatbot called PARRY was produced in 1972. Another chatbot, called ALICE, was developed in 1995 and used a pattern-matching algorithm, making it the first to use AIML '),
(11, 2, 'technology [8]. More and more intelligent bots have been developed since 2000. To \"understand\" human speech and react appropriately, they use natural language processing. Conversational systems have grown in parallel with developments in NLP and computing [6]. Apple Siri, IBM Watson, Amazon Alexa, Microsoft Cortana, and Google Assistant are just a few of the chatbots that have occasionally been created. The famous one that was recently developed was ChatGPT [8]. The figure II.1 represents the ev'),
(12, 2, 'olution of chatbots from early rule-based systems like ELIZA to advanced AI-driven models such as ChatGPT and GPT-4. The creation of ChatGPT in 2022 represents a significant advancement in chatbot development. The development of ChatGPT’s, from its first version, which had very simple attributes, up to ChatGPT4 with advanced natural language capabilities, proves how machine learning can be utilized for the development of intelligent and interesting chatbots. As technology advances, we can expect'),
(13, 2, ' to see higher-level chatbots in the future, with the potential to change how we interact with technology [7]. II.2.3 Types of Chatbots Chatbots can be classified into several categories depending on how they process user input and generate responses. II.2.3.1 Menu Button Based Chatbots The most basic form of a Chatbot is the Menu/Button based Chatbot. These chatbots take the form of buttons and top-down menus, are the most popular and simple type of chatbots available today. These chatbots foll'),
(14, 2, 'ow to the ideas of decision trees, in which you make choices in order to obtain the final responses. The user is instructed to make these choices by choosing their options and researching more to find the right answer from the AI. However, the performance of these menu-based chatbots is quite slow, and they are not completely accurate for giving the correct response [9]. II.2.3.2 Keyword recognition-based Chatbots These chatbots are a little more technologically advanced; they try to listen to w'),
(15, 2, 'hat the user types and use keywords from customer responses to respond appropriately. This bot uses AI and customizable keywords to react correctly [10]. Unfortunately, when multiple related questions have similar keywords, these chatbots will begin to fail [9]. II.2.3.3 Machine Learning Chatbots One of the most modern chatbots available today is Machine Learning or contextual chatbots. To understand the user\'s emotions, they make use of artificial intelligence and machine learning technologies '),
(16, 2, 'like voice recognition and speech-to-text conversion algorithms [9]. These bots provide answers and self-improvement based on what customers ask and how they ask it [10]. II.2.3.4 Hybrid Chatbots These bots will have both AI-enabled chatbots and menu drive chatbots. Hybrid chatbots have gained significant popularity in recent years. People may be too lazy to type and respond to every question posed by users in real-time scenarios. So, when a set of questions with a list of options is provided in'),
(17, 2, ' another flow, users can change how they respond based on what is most convenient for them. These hybrid bots are used by a large number of complex e-commerce websites. They will offer a menu-driven selection of products, and occasionally they will also have contextual conversations with customers to increase their interaction with their offerings. This makes the bot a significant development in the history of chatbots [11]. II.2.3.5 Voice Chatbots When voice-based chatbots were created, the pri'),
(18, 2, 'mary benefit and development of chatbots became apparent. because of the fact that many users don\'t want to type. These difficulties are all solved by voice bots. [11]. These chatbots use user-spoken speech as input to generate creative tasks or answers. These chatbots may be made by developers utilizing application programming interfaces for voice recognition and text-to-speech. Apple Siri and Amazon Alexa are two examples [10]. II.3 Chatbots Architecture The architecture of a chatbot is an imp'),
(19, 2, 'ortant element that dictates how user inputs are processed and responses are generated. While there can be differences in chatbot architecture depending on their usage, most chatbots share a similar structure. User input messages, intent classification, entity recognition, response generation, and the final response are all integral parts of a chatbot’s architecture as shown in Figure II.2 [12]. A typical chatbot architecture includes the following steps [13]: 1. Accepting inputs from the user t'),
(20, 2, 'hrough the interface. 2. Analyzing inputs using NLP techniques to understand what the user is asking for. 3. Sending instructions to perform a certain task. 4. Accessing data from various sources such as databases and APIs. 5. Updating dialogue context through dialogue managers. 6. Providing the final output to the user. By following these steps, users can interact efficiently with chatbots. II.4 Chatbot Techniques The development of a chatbot requires the integration of multiple techniques that'),
(21, 2, ' work together to make natural conversation possible. These methods are the foundation of conversational systems. The following subsections present the most important approaches used in chatbots systems. II.4.1 Machine Learning Machine learning is a part of AI that tries to make algorithms that let machines learn from data and change how they act without needing help from people. These systems can find patterns in data and get better over time, which makes them good for solving hard problems in '),
(22, 2, 'many areas, like recognizing images, predicting trends, or even recommending content [16]. Machine learning algorithms are primarily classified into three types [17]: Supervised learning: is like learning from a teacher. The system learns from a dataset that already has the right answers (labels) in it. The system could make predictions based on what it has learned new information after training. Unsupervised learning: is a kind of machine learning that uses data that doesn\'t have labels to trai'),
(23, 2, 'n the model. It can find groups, patterns, or structures on its own. Reinforcement learning: include an agent that learns by interacting with its environment and getting rewards. or consequences for its actions, and gradually changing it to get the best results. II.4.2 Natural Language Processing Natural Language Processing (NLP) is an area of machine learning that works with text and speech. Computers can intelligently and practically analyze, comprehend, and derive meaning from human language '),
(24, 2, 'through the use of natural language processing. Developers can do tasks like automatic summarization, translation, named entity recognition, relationship extraction, sentiment analysis, audio recognition, and topic segmentation by organizing and structuring knowledge using Natural Language Processing [14]. NLP enables chatbots to convert user queries whether text-based or voice based into structured data that machines can understand [15]. This process consists of the following steps [15]: Tokeni'),
(25, 2, 'zation: Also known as lexical analysis, this is the process of breaking down the words that make up a sentence into smaller parts. These are known as tokens, based on their meaning and their relationship to the sentence as a whole. Normalization: Also known as lexical analysis, this is the process of checking words for typographical errors and converting them to a standard form. For example, the word “tmrw” would be converted to “tomorrow.” Entity recognition: The process of searching for keywor'),
(26, 2, 'ds to identify the topic of the conversation. Semantic analysis: The process of inferring the meaning of a sentence by understanding the meaning of each word and its relationship to the overall structure. II.4.3 Deep Learning Deep Learning (DL) is a machine learning technique that uses multiple layers of nonlinear processing units to extract data features from large datasets, allowing computer networks to autonomously learn concepts through complex iterative calculations. It involves multiple la'),
(27, 2, 'yers of nonlinear processing units to extract features from data [18]. These systems are great for things like recognizing pictures, translating automatically, and recognizing voices because they can learn how to represent language in complex ways [16]. Deep learning is based on both supervised and unsupervised learning methods. What makes it different is that it can automatically extract features from large amounts of data without needing to do it by hand [16]. II.4.4 Large Language Models Larg'),
(28, 2, 'e Language Model (LLM) technology is an advanced artificial intelligence technology with multiple natural language processing capabilities, including understanding, recognizing, translating, predicting and generating text or other content. These models are called “Large” because they use a huge number of parameters and are trained on large-scale datasets, this enables large models to deeply understand and express human language and other complex data types. Essentially, large language models are'),
(29, 2, ' a form of deep neural network models [19]. As illustrated in Figure II.3 below, LLMs have been developed using deep learning principles and lie at the crossroads of machine learning and natural language processing, enabling effective language understanding and generation. The core of large language models is a special neural network structure called the Transformer [19]. Large language models are trained on massive amounts of data to help artificial intelligence predict user prompts and generat'),
(30, 2, 'e human-like responses. They power generative artificial intelligence tools such as ChatGPT from OpenAI and Google Bard [19]. II.4.5 Retrieval Augmented Generation RAG, or Retrieval-Augmented Generation, is an approach in AI that combines the strengths of large language models (LLM) with information retrieval. This approach enhances the effectiveness of LLMs in performing tasks that require domain knowledge, as it ensures that the content generated is up-to-date and accurate, compared to traditi'),
(31, 2, 'onal language models that only use the parameters derived from historical data. The RAG system operates with three stages [21]: Retrieval Stage: Identification of relevant data from the repository of documents that semantically matches the user’s query. Augmentation Stage: Enhancement of search contexts through relevant information to enable the language model to obtain domain-specific knowledge. Generation Stage: Lastly, the AI generates a plausible answer in reference to the retrieved data. II'),
(32, 2, '.5 Chatbot Development tools The development of chatbot systems requires specialized tools and platforms that facilitate their design, deployment, and management. These tools can be categorized into low code and medium code platforms and from scratch II.5.1 Low Code and Medium Code Platforms These platforms enable chatbot development with minimal programming effort: II.5.1.1 Google Dialogflow A conversational platform called Dialogflow is used to create and develop speech and chatbots. This plat'),
(33, 2, 'form was developed by Google to provide better services. With minimal coding, we can build a chatbot. More than 20 languages are supported by its Natural Language Processing. Slack, Kik, Line, Twitter, Viber, Facebook Messenger, Skype, and more chat services are supported by Dialogflow. Google Dialogflow offers a REST API that allows us to integrate the chatbot with our own chatbot application. There are two versions of this tool: a paid version and a standard edition [12]. II.5.1.2 IBM Watson I'),
(34, 2, 'BM Watson is a back-end AI used by several academic libraries to offer more complex search support and information retrieval, providing intelligent responses to user inquiries. By allowing natural-language query interfaces that can decipher complicated user queries and extract pertinent data from enormous databases, this AI application improves the libraries\' capabilities. Libraries can improve overall customer satisfaction by streamlining their services and facilitating rapid and efficient info'),
(35, 2, 'rmation access with the integration of IBM Watson [12]. II.5.1.3 Microsoft Bot Chatbots are created using The Microsoft bot interfaces with current Microsoft services with ease. Channel connectors and the Bot Builder SDK are two of its components. The chatbot is connected to many messaging services using a channel connector. When building a chatbot, the logic is applied using the Bot Builder SDK. Versions of Java, Python, C#, and Javascript are supported by this SDK. Natural language understandi'),
(36, 2, 'ng services can be readily integrated with the Bot Builder SDK. LUIS is a cloud-based artificial intelligence service from Microsoft that makes use of natural language processing and machine learning technology. LUIS is used by this technology to interpret talks and highlight crucial details [12]. II.5.1.4 Botpress The website Botpress is a conversational artificial intelligence (IA) platform designed to assist businesses in the healthcare, financial, e-commerce, educational, and other sectors i'),
(37, 2, 'n developing open-source chatbots. The responsible parties can incorporate chatbots into websites and use a central table to gather data on engagement metrics, which enables them to add value to their business through the use of IA. Botpress is the first next-generation chatbot creation studio powered by OpenAI that allows you to create bots like ChatGPT for a project or business. It is composed of open development tools to understand text and automate complex conversations [12]. II.5.1.5 RASA R'),
(38, 2, 'asa is an open-source platform for creating voice and text-based conversational chatbots. Large corporations use Rasa. Rasa Core and Rasa NLU are the two main parts of RASA. Rasa Core is used to create conversational assistants. One element of Rasa Core is dialogue management. Rasa Core is written in Python and supports Facebook Messenger, Twilio, Telegram, and Slack. Rasa NLU (Natural Language Understanding) manages the classification, entity extraction, and response retrieval processes. Rasa o'),
(39, 2, 'ffers a premium and upgraded version. The Rasa framework has a graphical user interface, enterprise-grade support, and APIs. A chatbot can be set up on our own server [12]. II.5.2 Building from Scratch Creating a chatbot from scratch requires a modular architecture based on workflow processes that incorporate NLP, ML, DL, RAG, and LLM technologies. They serve different purposes in this process. Specifically, NLP is used for preprocessing and structuring data, whereas ML and DL algorithms perform'),
(40, 2, ' intent detection and semantic analysis. RAG finds relevant information from the outside world, and LLM generates a contextually appropriate reply to the user. All components are assembled into a series of processing steps where the output from one step is input for another until the final response is generated. This method offers more flexibility compared to low code and medium code approaches. Some of the most important tools used in these techniques are: For ML/DL: scikit-learn, TensorFlow, P'),
(41, 2, 'yTorch, and Keras For NLP: spaCy and NLTK For LLMs: Ollama and Hugging Face Transformers For RAG: LangChain, LlamaIndex, FAISS, and ChromaDB II.6 Comparison of Chatbot Techniques and Development Tools To provide a clear and structured understanding of the main techniques used in chatbot development, it is essential to compare these approaches in terms of their advantages, disadvantages, and related tools. Table II.1 gives a concise comparison of these techniques. References [1] A. J. Adetayo, “A'),
(42, 2, 'rtificial intelligence chatbots in academic libraries: The rise of ChatGPT,” Library Hi Tech News, vol. 40, no. 3, pp. 18–21, 2023. [2] S. Nakaziba et al., “Application of artificial intelligence in academic libraries in low- and middle-income countries: a scoping review,” Discover Education, Mar. 2026, doi: 10.1007/s44217-026-01308-0. [3] E. A. Kadasah, “Artificial Intelligence Powered Chatbots for Business,” International Journal of Information Technology and Business, vol. 4, no. 2, pp. 61-66'),
(43, 2, ', 2023. [4] P. Smutny and P. Schreiberova, “Chatbots for learning: A review of educational chatbots for the Facebook Messenger,” Computers & Education, vol. 151, p. 103862, Jul. 2020. [5] T. Gaikwad, “Artificial intelligence based chat-bot,” International Journal for Research in Applied Science and Engineering Technology, vol. 6, no. 4, pp. 2305–2306, 2018. [6] W. S. Nsaif, H. M. Salih, H. H. Saleh, and B. T. Al-Nuaimi, “Conversational Agents: An Exploration into Chatbot Evolution, Architecture,'),
(44, 2, ' and Important Techniques,” The Eurasia Proceedings of Science, Technology, Engineering & Mathematics (EPSTEM), vol. 27, pp. 246-262, May 2-5, 2024. [7] K. Wang, “From ELIZA to ChatGPT: A brief history of chatbots and their evolution,” Proceedings of the 2023 International Conference on Machine Learning and Automation, vol. 39, pp. 57-62, 2023. [8] C. Chakraborty, S. Pal, M. Bhattacharya, S. Dash, and S.-S. Lee, “Overview of Chatbots with special emphasis on artificial intelligence-enabled ChatG'),
(45, 2, 'PT in medical science,” Frontiers in Artificial Intelligence, vol. 6, Oct. 2023. [9] A. Gupta, D. Hathwar, and A. Vijayakumar, “Introduction to AI Chatbots,” International Journal of Engineering Research & Technology (IJERT), vol. 09, no. 7, pp. 255-258, Jul. 2020. [10] B. O. Oghuvbu and H. E. Okoh, “Artificial intelligence (AI) enabled reference services in libraries,” Journal of Library Services and Technologies, vol. 7, no. 2, pp. 169–183, Jun. 2025. [11] Supreetha. H. V, “A survey on various'),
(46, 2, ' types of chatbots,” International Research Journal of Engineering and Technology (IRJET), vol. 09, no. 7, pp. 688-692, Jul. 2022. [12] B. Deshpande and M. B. Chandak, “A survey of designing tools for chatbot application,” International Journal of Health Sciences, vol. 6, no. S5, pp. 1403–1413, Jun. 2022. [13] M. F. Guerri, “A Deep Learning-based approach for Chatbot: medical assistance a case study,” Master’s thesis, Department of Computer Science, University of Mohamed Khider, Biskra, Algeria,'),
(47, 2, ' 2021. [14] M. Agarwal, “An Overview of Natural Language Processing,” International Journal for Research in Applied Science & Engineering Technology, vol. 7, no. 5, pp. 2811–2813, May 2019. [15] S. A. F. Abdelghany, \"Chatbots and Their Uses in Information Institutions: An Exploratory Analytical Study\", Cairo Univ. J., Nov. 2022 (in Arabic). [16] F. Charef and S. Dib, \"PsyBot: An Intelligent Chatbot for Psychological Support,\" Master’s thesis, Department of Computer Science, University Abou Bakr '),
(48, 2, 'Belkaïd, Tlemcen, Algeria, 2025 (in French). [17] M. Berrai and K. Kacimi, \"Development of an Intelligent Online Response System (Chatbot) for Mental Illnesses and Severe Pathologies Based on Artificial Intelligence Models,\" Master\'s thesis, Dept. Biomedical Eng., University Abou Bakr Belkaïd, Tlemcen, Algeria, 2025. [18] C. Afifi, \"Deploying Artificial Intelligence techniques for Supporting Decisions in the Business Process Area,\" Ph.D. dissertation, Dept. Comput. Sci., University of 8 May 1945'),
(49, 2, ', Guelma, Algeria, 2025. [19] J. Li, F. He, X. Shen, H. Hu, Z. Cha, and Y. Wei, “Overview of Large Language Models,” Computer Simulation in Application, vol. 3, pp. 31–35, 2025. [20] P. Astrino, \"RAG Chatbot System,\" Master\'s thesis, Dept. Data Analytics for Business and Society, Ca\' Foscari University of Venice, Italy, 2025. [21] M. Kar, \"RAG Chatbot: Technical Architecture & System Documentation (v. 2.0 Enterprise Edition),\" Technical Reference Manual, Nov. 6, 2025. [22] E. Mueller, S. Desai, '),
(50, 2, 'M. Lundberg, S. Somara, C. Kengla, J. Schmidt, and K. Mitra, “Integrating 3D bioprinting and AI in healthcare,” Current Stem Cell Reports, vol. 12, no. 1, Feb. 2026.');

-- --------------------------------------------------------

--
-- Structure de la table `conversations`
--

CREATE TABLE `conversations` (
  `id` int(11) NOT NULL,
  `user_email` varchar(255) NOT NULL,
  `title` varchar(255) DEFAULT 'محادثة جديدة',
  `created_at` timestamp NOT NULL DEFAULT current_timestamp(),
  `updated_at` timestamp NOT NULL DEFAULT current_timestamp() ON UPDATE current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Déchargement des données de la table `conversations`
--

INSERT INTO `conversations` (`id`, `user_email`, `title`, `created_at`, `updated_at`) VALUES
(2, 'QQQQ@gmail.com', 'New Conversation', '2026-04-26 22:19:12', '2026-04-26 22:19:12'),
(3, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 07:58:03', '2026-05-03 21:36:04'),
(4, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 15:03:15', '2026-04-27 22:09:35'),
(5, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:06:42', '2026-04-27 22:06:42'),
(6, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:06:42', '2026-04-27 22:06:42'),
(7, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:06:43', '2026-04-27 22:06:43'),
(8, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:06:46', '2026-04-27 22:06:46'),
(9, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:06:47', '2026-04-27 22:06:47'),
(10, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:06:47', '2026-04-27 22:06:47'),
(11, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:07:02', '2026-04-27 22:07:02'),
(12, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:07:09', '2026-04-27 22:07:09'),
(13, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:07:09', '2026-04-27 22:07:09'),
(14, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:07:11', '2026-04-27 22:07:11'),
(15, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:07:12', '2026-04-27 22:07:12'),
(16, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:07:23', '2026-04-27 22:07:23'),
(17, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:07:23', '2026-04-27 22:07:23'),
(18, 'QQQQ@gmail.com', 'New Conversation', '2026-04-27 22:10:39', '2026-04-27 22:10:39'),
(19, 'QQQQ@gmail.com', 'New Conversation', '2026-04-29 11:38:39', '2026-04-29 11:38:54'),
(20, 'QQQQ@gmail.com', 'New Conversation', '2026-04-30 18:34:37', '2026-04-30 18:34:37'),
(22, 'QQQQ@gmail.com', 'New Conversation', '2026-04-30 18:50:19', '2026-04-30 18:50:19'),
(24, 'QQQQ@gmail.com', 'محادثة جديدة', '2026-04-30 22:40:57', '2026-04-30 22:40:57'),
(25, 'QQQQ@gmail.com', 'محادثة جديدة', '2026-04-30 22:40:59', '2026-04-30 22:40:59'),
(26, 'QQQQ@gmail.com', 'New Conversation', '2026-04-30 23:06:39', '2026-04-30 23:06:39'),
(27, 'QQQQ@gmail.com', 'New Conversation', '2026-04-30 23:09:39', '2026-04-30 23:09:39'),
(29, 'QQQQ@gmail.com', 'New Conversation', '2026-04-30 23:17:17', '2026-04-30 23:17:17'),
(30, 'QQQQ@gmail.com', 'New Conversation', '2026-04-30 23:30:30', '2026-04-30 23:30:30'),
(31, 'QQQQ@gmail.com', 'New Conversation', '2026-04-30 23:30:42', '2026-04-30 23:30:42'),
(32, 'QQQQ@gmail.com', 'New Conversation', '2026-04-30 23:44:02', '2026-04-30 23:44:02'),
(33, 'QQQQ@gmail.com', 'New Conversation', '2026-04-30 23:44:02', '2026-04-30 23:44:02'),
(34, 'QQQQ@gmail.com', 'New Conversation', '2026-05-01 16:34:26', '2026-05-01 16:34:26'),
(35, 'QQQQ@gmail.com', 'New Conversation', '2026-05-01 16:34:26', '2026-05-01 16:34:26'),
(36, 'QQQQ@gmail.com', 'New Conversation', '2026-05-01 16:34:33', '2026-05-01 16:34:33'),
(37, 'QQQQ@gmail.com', 'New Conversation', '2026-05-02 15:29:34', '2026-05-02 15:29:34'),
(38, 'QQQQ@gmail.com', 'New Conversation', '2026-05-02 15:30:47', '2026-05-02 15:30:47'),
(39, 'QQQQ@gmail.com', 'New Conversation', '2026-05-02 15:52:23', '2026-05-02 15:52:23'),
(40, 'QQQQ@gmail.com', 'New Conversation', '2026-05-02 15:52:28', '2026-05-02 15:52:28'),
(41, 'QQQQ@gmail.com', 'New Conversation', '2026-05-02 15:52:30', '2026-05-02 15:52:30'),
(42, 'QQQQ@gmail.com', 'New Conversation', '2026-05-02 15:52:31', '2026-05-02 15:52:31'),
(43, 'QQQQ@gmail.com', 'New Conversation', '2026-05-02 15:52:31', '2026-05-02 15:52:31'),
(44, 'QQQQ@gmail.com', 'New Conversation', '2026-05-02 15:52:32', '2026-05-02 15:52:32'),
(45, 'QQQQ@gmail.com', 'New Conversation', '2026-05-02 15:52:32', '2026-05-02 15:52:32'),
(46, 'QQQQ@gmail.com', 'New Conversation', '2026-05-02 15:52:36', '2026-05-02 15:52:36'),
(47, 'QQQQ@gmail.com', 'New Conversation', '2026-05-02 15:52:36', '2026-05-02 15:52:36'),
(48, 'QQQQ@gmail.com', 'New Conversation', '2026-05-02 15:52:36', '2026-05-02 15:52:36'),
(49, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 17:54:31', '2026-05-03 17:54:31'),
(50, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 18:06:49', '2026-05-03 18:06:49'),
(51, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 18:21:11', '2026-05-03 18:21:11'),
(52, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 18:21:17', '2026-05-03 18:21:17'),
(53, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 18:21:22', '2026-05-03 18:21:22'),
(54, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 18:21:30', '2026-05-03 18:21:30'),
(55, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 18:21:31', '2026-05-03 18:21:31'),
(56, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 18:27:20', '2026-05-03 18:27:20'),
(57, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 18:46:27', '2026-05-03 18:46:27'),
(58, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 18:46:28', '2026-05-03 18:46:28'),
(59, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 21:23:38', '2026-05-03 21:23:38'),
(60, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 21:35:02', '2026-05-03 21:35:47'),
(61, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 21:36:17', '2026-05-03 21:36:21'),
(62, 'QQQQ@gmail.com', 'New Conversation', '2026-05-03 21:36:24', '2026-05-03 21:36:24'),
(70, 'fedlaoui@gmail.com', 'New Conversation', '2026-05-03 22:22:13', '2026-05-03 22:22:13'),
(71, 'fedlaoui@gmail.com', 'New Conversation', '2026-05-03 22:22:14', '2026-05-03 22:22:14'),
(79, 'fedlaoui@gmail.com', 'New Conversation', '2026-05-03 23:42:12', '2026-05-03 23:42:12'),
(82, 'fedlaoui@gmail.com', 'New Conversation', '2026-05-04 01:08:18', '2026-05-04 01:08:18'),
(88, 'fedlaoui@gmail.com', 'محادثة جديدة', '2026-05-04 18:39:27', '2026-05-04 18:39:27'),
(89, 'fedlaoui@gmail.com', 'محادثة جديدة', '2026-05-04 18:57:47', '2026-05-04 18:57:47'),
(90, 'fedlaoui@gmail.com', 'محادثة جديدة', '2026-05-04 22:20:10', '2026-05-04 22:20:10'),
(96, 'fedlaoui@gmail.com', 'New Conversation', '2026-05-06 00:05:14', '2026-05-06 00:05:14'),
(102, 'fedlaoui@gmail.com', 'New Conversation', '2026-05-06 00:23:55', '2026-05-06 00:26:22'),
(103, 'fedlaoui@gmail.com', 'New Conversation', '2026-05-06 00:27:50', '2026-05-06 00:27:50'),
(104, 'fedlaoui@gmail.com', 'New Conversation', '2026-05-06 00:27:52', '2026-05-06 00:27:56'),
(105, 'fedlaoui@gmail.com', 'New Conversation', '2026-05-06 00:32:19', '2026-05-06 00:32:28'),
(106, 'fedlaoui@gmail.com', 'New Conversation', '2026-05-06 00:35:01', '2026-05-06 00:35:05'),
(108, 'fedlaoui@gmail.com', 'hi', '2026-05-06 22:24:19', '2026-05-06 22:33:38'),
(116, 'fedlaoui@gmail.com', 'لخص لي هذا الكتاب', '2026-05-08 21:14:05', '2026-05-08 21:21:59'),
(117, 'fedlaoui@gmail.com', 'hi', '2026-05-14 18:39:36', '2026-05-14 18:49:51'),
(118, 'fedlaoui@gmail.com', 'أين المكتبة', '2026-05-14 20:13:37', '2026-05-14 20:13:53'),
(119, 'fedlaoui@gmail.com', 'ما ساعات العمل', '2026-05-14 21:52:58', '2026-05-14 21:52:58'),
(120, 'achour@gmail.com', 'hi', '2026-05-15 21:22:11', '2026-05-15 21:22:20'),
(122, 'achour@gmail.com', 'ااهلا', '2026-05-17 22:09:23', '2026-05-17 22:09:23'),
(123, 'achour@gmail.com', 'اهلا', '2026-05-17 22:12:34', '2026-05-17 22:22:50'),
(124, 'achour@gmail.com', 'اهلا', '2026-05-17 22:50:42', '2026-05-17 23:15:13'),
(125, 'achour@gmail.com', 'السلام عليكم', '2026-05-18 15:29:06', '2026-05-18 21:53:23');

-- --------------------------------------------------------

--
-- Structure de la table `messages`
--

CREATE TABLE `messages` (
  `id` int(11) NOT NULL,
  `conversation_id` int(11) NOT NULL,
  `role` enum('user','bot') NOT NULL,
  `content` text NOT NULL,
  `created_at` timestamp NOT NULL DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Déchargement des données de la table `messages`
--

INSERT INTO `messages` (`id`, `conversation_id`, `role`, `content`, `created_at`) VALUES
(9, 3, 'user', 'Search for a book', '2026-04-27 07:58:11'),
(10, 3, 'bot', '🔍 What book are you looking for?', '2026-04-27 07:58:11'),
(11, 3, 'user', 'PYTHON', '2026-04-27 07:58:20'),
(12, 3, 'bot', '✅ Book found:\n📖 Python Basics\n📖 Python Basics\n', '2026-04-27 07:58:23'),
(13, 4, 'user', 'HELLO CHAT BOT', '2026-04-27 15:03:24'),
(14, 4, 'bot', 'Hello, how can I help you?', '2026-04-27 15:03:24'),
(15, 4, 'user', 'DO YOU HAVE A BOOK', '2026-04-27 15:03:37'),
(16, 4, 'bot', '🔍 What book are you looking for?', '2026-04-27 15:03:38'),
(17, 4, 'user', 'نرر', '2026-04-27 22:09:35'),
(18, 4, 'bot', '❌ لم أجد هذا الكتاب. هل تريد إعادة المحاولة؟', '2026-04-27 22:09:35'),
(21, 19, 'user', 'hi', '2026-04-29 11:38:54'),
(22, 19, 'bot', 'Hi there!', '2026-04-29 11:38:54'),
(53, 60, 'user', 'hi', '2026-05-03 21:35:07'),
(54, 60, 'bot', '📚 My services include:\n🔍 Book Search\n📝 Text Summarization\n💡 Book Recommendations\n📖 Book Borrowing\nℹ️ Book Information\n🔄 Loan Renewal\n📥 Book Returns\n🕐 Library Hours\n📍 Library Location\n📋 Library Rules\n\nChoose what you need and I\'ll be right there!', '2026-05-03 21:35:07'),
(55, 60, 'user', 'hi', '2026-05-03 21:35:08'),
(56, 60, 'bot', '📚 My services include:\n🔍 Book Search\n📝 Text Summarization\n💡 Book Recommendations\n📖 Book Borrowing\nℹ️ Book Information\n🔄 Loan Renewal\n📥 Book Returns\n🕐 Library Hours\n📍 Library Location\n📋 Library Rules\n\nChoose what you need and I\'ll be right there!', '2026-05-03 21:35:08'),
(57, 60, 'user', 'hi', '2026-05-03 21:35:14'),
(58, 60, 'bot', 'Hi there! I\'m your smart library assistant. What can I do for you?', '2026-05-03 21:35:14'),
(59, 60, 'user', 'hi', '2026-05-03 21:35:14'),
(60, 60, 'bot', 'Hi there! I\'m your smart library assistant. What can I do for you?', '2026-05-03 21:35:15'),
(61, 60, 'user', 'اهلا', '2026-05-03 21:35:21'),
(62, 60, 'bot', 'وعليكم السلام ورحمة الله! بماذا يمكنني خدمتك؟', '2026-05-03 21:35:21'),
(63, 60, 'user', 'اهلا', '2026-05-03 21:35:22'),
(64, 60, 'bot', 'وعليكم السلام ورحمة الله! بماذا يمكنني خدمتك؟', '2026-05-03 21:35:22'),
(65, 60, 'user', 'اريد توقيت عمل المكتبة', '2026-05-03 21:35:34'),
(66, 60, 'bot', '🕐 أوقات عمل المكتبة:\nالأحد - الخميس: 8:00 ص – 8:00 م\nالجمعة: مغلق\nالسبت: 9:00 ص – 5:00 م', '2026-05-03 21:35:34'),
(67, 60, 'user', 'اريد توقيت عمل المكتبة', '2026-05-03 21:35:34'),
(68, 60, 'bot', '🕐 أوقات عمل المكتبة:\nالأحد - الخميس: 8:00 ص – 8:00 م\nالجمعة: مغلق\nالسبت: 9:00 ص – 5:00 م', '2026-05-03 21:35:35'),
(69, 60, 'user', 'جيد', '2026-05-03 21:35:40'),
(70, 60, 'bot', '📚 ما هو المجال أو التخصص الذي تهتم به؟\n(مثال: تاريخ، علوم، روايات، برمجة، تنمية ذاتية...)', '2026-05-03 21:35:40'),
(71, 60, 'user', 'جيد', '2026-05-03 21:35:40'),
(72, 60, 'bot', '📚 ما هو المجال أو التخصص الذي تهتم به؟\n(مثال: تاريخ، علوم، روايات، برمجة، تنمية ذاتية...)', '2026-05-03 21:35:40'),
(73, 60, 'user', 'لا اريد', '2026-05-03 21:35:47'),
(74, 60, 'bot', '❌ لم أجد كتباً في هذا المجال. جرب تخصصاً آخر.', '2026-05-03 21:35:47'),
(75, 60, 'user', 'لا اريد', '2026-05-03 21:35:47'),
(76, 60, 'bot', '❌ لم أجد كتباً في هذا المجال. جرب تخصصاً آخر.', '2026-05-03 21:35:47'),
(77, 3, 'user', 'اهلا', '2026-05-03 21:36:03'),
(78, 3, 'bot', 'وعليكم السلام ورحمة الله! بماذا يمكنني خدمتك؟', '2026-05-03 21:36:03'),
(79, 3, 'user', 'اهلا', '2026-05-03 21:36:03'),
(80, 3, 'bot', 'وعليكم السلام ورحمة الله! بماذا يمكنني خدمتك؟', '2026-05-03 21:36:04'),
(81, 61, 'user', 'ةتت', '2026-05-03 21:36:20'),
(82, 61, 'bot', 'مرحباً! كيف يمكنني مساعدتك اليوم؟ 😊', '2026-05-03 21:36:20'),
(83, 61, 'user', 'ةتت', '2026-05-03 21:36:21'),
(84, 61, 'bot', 'مرحباً! كيف يمكنني مساعدتك اليوم؟ 😊', '2026-05-03 21:36:21'),
(435, 102, 'user', 'hi', '2026-05-06 00:23:58'),
(436, 102, 'bot', 'Error: Unable to reach Mistral model.', '2026-05-06 00:23:58'),
(437, 102, 'user', 'hi', '2026-05-06 00:26:22'),
(438, 102, 'bot', 'Error: Unable to reach Mistral model.', '2026-05-06 00:26:22'),
(439, 104, 'user', 'hi', '2026-05-06 00:27:55'),
(440, 104, 'bot', 'Error: Unable to reach Mistral model.', '2026-05-06 00:27:56'),
(441, 105, 'user', 'hi', '2026-05-06 00:32:23'),
(442, 105, 'bot', 'خطأ من السيرفر: 400', '2026-05-06 00:32:23'),
(443, 105, 'user', 'hi', '2026-05-06 00:32:27'),
(444, 105, 'bot', 'خطأ من السيرفر: 400', '2026-05-06 00:32:28'),
(445, 106, 'user', 'hi', '2026-05-06 00:35:05'),
(446, 106, 'bot', 'خطأ من السيرفر: 400 - تأكد من إعدادات النموذج', '2026-05-06 00:35:05'),
(449, 108, 'user', 'hi', '2026-05-06 22:24:20'),
(450, 108, 'bot', 'Welcome! I\'m here to help you with anything library-related 📚', '2026-05-06 22:24:20'),
(451, 108, 'user', 'ok', '2026-05-06 22:25:36'),
(452, 108, 'bot', 'Hey! Nice to see you! How may I assist you?', '2026-05-06 22:25:36'),
(453, 108, 'user', 'bye', '2026-05-06 22:26:20'),
(454, 108, 'bot', 'Farewell! I\'m always here whenever you need me 👋', '2026-05-06 22:26:20'),
(455, 108, 'user', 'من انت', '2026-05-06 22:29:19'),
(456, 108, 'bot', 'يمكنك مناداتي مساعد المكتبة! أنا هنا لخدمتك.', '2026-05-06 22:29:19'),
(457, 108, 'user', 'هل يمكنك تلخيص نص', '2026-05-06 22:29:29'),
(458, 108, 'bot', 'أنا بوت المكتبة الذكي، برمجت خصيصاً لمساعدتك في إيجاد الكتب وإدارتها.', '2026-05-06 22:29:29'),
(459, 108, 'user', 'ماذا عن تلخيص النصوص', '2026-05-06 22:29:43'),
(460, 108, 'bot', '📝 ما اسم الكتاب الذي تريد تلخيصه؟\nسأبحث عنه في قاعدة البيانات وأعرض ملخصه لك.', '2026-05-06 22:29:43'),
(461, 108, 'user', 'file', '2026-05-06 22:29:54'),
(462, 108, 'bot', '📖 **Book Summary: file.pdf**\n\n────────────────────────────────────────\n\n**Introduction:** Using the experta library (or pyknow ), build a backward-chaining rule system for a tiny domain of your choosing.. Screenshots Include screeshots of at least one full test of your project Code structure Explain the main components of your code: files, classes and main functions used.. Code must be shared via a github repository link 3.\n\n**Part 2:** ust be organized into files and classes and properly commented 4.. third Explain in what way is building an Expert System different from the regular programming you learned in other classes.. AI Disclaimer If you used an AI tool to build this project, explain how did you make sure not to be copying code without und.\n\n**Conclusion:** erstanding.\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n\n─\n📊 Summarized 3 parts of the book.\n💡 Would you like more details about a specific part?', '2026-05-06 22:29:54'),
(463, 108, 'user', 'الجزائر', '2026-05-06 22:30:16'),
(464, 108, 'bot', 'الشكر لك على ثقتك بنا! هل تحتاج شيئاً آخر؟', '2026-05-06 22:30:17'),
(465, 108, 'user', 'انت غبي', '2026-05-06 22:30:46'),
(466, 108, 'bot', 'لا شكر على واجب! أنا هنا من أجلك 🌟', '2026-05-06 22:30:46'),
(467, 108, 'user', 'اريد كتب موجودة في قاعدة البيانان', '2026-05-06 22:33:22'),
(468, 108, 'bot', '📚 هل تريد عرض جميع الكتب أم كتب تصنيف معين؟\nاكتب اسم التصنيف أو اكتب \'الكل\' لعرض جميع الكتب.', '2026-05-06 22:33:22'),
(469, 108, 'user', 'كل الكتب', '2026-05-06 22:33:29'),
(470, 108, 'bot', '❌ لا توجد كتب مطابقة في قاعدة البيانات.', '2026-05-06 22:33:29'),
(471, 108, 'user', 'الكل', '2026-05-06 22:33:33'),
(472, 108, 'bot', '📚 هل تريد عرض جميع الكتب أم كتب تصنيف معين؟\nاكتب اسم التصنيف أو اكتب \'الكل\' لعرض جميع الكتب.', '2026-05-06 22:33:33'),
(473, 108, 'user', 'الكل', '2026-05-06 22:33:35'),
(474, 108, 'bot', '📚 قائمة الكتب — الصفحة 1 من 1 (الإجمالي: 1 كتاب)\n───────────────────────────────────\n1. 📖 file.pdf\n───────────────────────────────────\n', '2026-05-06 22:33:35'),
(475, 108, 'user', 'شكرا', '2026-05-06 22:33:38'),
(476, 108, 'bot', 'على الرحب والسعة! يسعدني دائماً مساعدتك 😊', '2026-05-06 22:33:38'),
(521, 116, 'user', 'لخص لي هذا الكتاب', '2026-05-08 21:14:05'),
(522, 116, 'bot', '📝 ما اسم الكتاب الذي تريد تلخيصه؟\nسأبحث عنه في قاعدة البيانات وأعرض ملخصه لك.', '2026-05-08 21:14:05'),
(523, 116, 'user', 'file', '2026-05-08 21:18:16'),
(524, 116, 'bot', '📖 **Book Summary: file.pdf**\n────────────────────────────────────────\n\nHere is a clear and organized summary of the text in bullet points under 250 words:\n\n**Project Requirements:**\n\n* Build a backward-chaining rule system using the experta library or pyknow\n* Choose a tiny domain for your project\n* Share your code via a GitHub repository link\n* Organize your code into files, classes, and properly comment it\n* Provide screenshots of at least two full tests of your project\n\n**Submission Guidelines:**\n\n* Upload a PDF file containing the required information (see below)\n* Do not submit in any other format\n\n**Required Information for Submission:**\n\n1. First test screenshot\n2. Second test screenshot\n3. Code structure explanation (files, classes, and main functions used)\n\n**What\'s Different about Building an Expert System:**\n\nBuilding an expert system is different from regular programming because it involves creating a knowledge-based system that can reason and make decisions based on rules and data.\n\n**Using AI Tools:**\n\nIf you used an AI tool to build this project, be sure not to copy code without understanding by:\n\n* Reading the documentation and understanding how the tool works\n* Modifying the code to fit your specific needs and domain\n* Providing a clear explanation of how you used the AI tool in your submission\n\n────────────────────────────────────────\n📊 3 parts from DB  •  🤖 llama3\n💡 Would you like to borrow this book?', '2026-05-08 21:18:16'),
(525, 116, 'user', 'file', '2026-05-08 21:21:58'),
(526, 116, 'bot', '📖 **Book Summary: file.pdf**\n────────────────────────────────────────\n\nHere is a summary of the text in clear bullet points under 250 words:\n\n**Project Requirements:**\n\n* Build a backward-chaining rule system using the experta library or pyknow for a tiny domain\n* Share code via GitHub repository link\n* Organize code into files, classes, and properly comment it\n* Include screenshots of at least two full tests of the project\n* Submit work as a PDF file with specific information (see below)\n\n**Submission Requirements:**\n\n* Upload a PDF file containing:\n	1. First section: team composition (1-3 members)\n	2. Second section: code structure (files, classes, main functions used)\n	3. Third section: screenshots of two tests\n\n**Expert System vs Regular Programming:**\n\n* Building an Expert System is different from regular programming in that it involves:\n	+ Creating a knowledge-based system that mimics human decision-making\n	+ Using rules and logic to reason about complex problems\n	+ Developing a system that can learn and adapt over time\n\n**AI Disclaimer:**\n\n* If using AI tools, ensure not to copy code without understanding by:\n	+ Reviewing the code thoroughly to understand how it works\n	+ Modifying the code to fit your project\'s specific needs\n	+ Citing any external sources or libraries used\n\n────────────────────────────────────────\n📊 3 parts from DB  •  🤖 llama3\n💡 Would you like to borrow this book?', '2026-05-08 21:21:58'),
(527, 117, 'user', 'hi', '2026-05-14 18:39:36'),
(528, 117, 'bot', 'Greetings! Feel free to ask me anything about books 📖', '2026-05-14 18:39:37'),
(529, 117, 'user', 'ماهي ساعات عمل المكتة', '2026-05-14 18:39:48'),
(530, 117, 'bot', '⏰ المكتبة مفتوحة من الأحد إلى الخميس من 8 صباحاً حتى 8 مساءً، والسبت من 9 إلى 5.', '2026-05-14 18:39:48'),
(531, 117, 'user', 'جيد شكرا', '2026-05-14 18:39:56'),
(532, 117, 'bot', '💡 بكل سرور! أخبرني بنوع الكتب التي تحب قراءتها وسأختار لك أفضلها.', '2026-05-14 18:39:56'),
(533, 117, 'user', 'ماهي الخدمات التي يقدمها شات بوت', '2026-05-14 18:40:16'),
(534, 117, 'bot', '❌ لم أجد كتباً في هذا المجال. جرب تخصصاً آخر.', '2026-05-14 18:40:16'),
(535, 117, 'user', 'لا اريد كتاب اريد الخدمات', '2026-05-14 18:40:29'),
(536, 117, 'bot', '📚 خدماتي تشمل:\n🔍 البحث عن الكتب\n📝 تلخيص النصوص\n💡 اقتراح كتب مناسبة\n📖 استعارة الكتب\nℹ️ معلومات عن الكتب\n🔄 تجديد الاستعارة\n📥 إرجاع الكتب\n🕐 ساعات العمل\n📍 موقع المكتبة\n📋 قواعد المكتبة\n\nاختر ما يناسبك وسأكون معك!', '2026-05-14 18:40:29'),
(537, 117, 'user', 'اريد معلومات حول كتاب', '2026-05-14 18:41:16'),
(538, 117, 'bot', '📝 ما اسم الكتاب الذي تريد تلخيصه؟\nسأبحث عنه في قاعدة البيانات وأعرض ملخصه لك.', '2026-05-14 18:41:16'),
(539, 117, 'user', 'file', '2026-05-14 18:49:51'),
(540, 117, 'bot', '📖 **Book Summary: file.pdf**\n────────────────────────────────────────\n\nHere is a clear and organized summary of the text in bullet points under 250 words:\n\n**Project Requirements:**\n\n* Build a backward-chaining rule system using experta library (or pyknow) for a tiny domain\n* Submit project as a PDF file only\n* Project must be shared via a GitHub repository link\n* Code must be organized into files and classes, properly commented, and contain at least 2 screenshots of test runs\n\n**Project Components:**\n\n* Files:\n	+ Main code files (e.g., `main.py`)\n	+ Supporting files (e.g., data files, configuration files)\n* Classes:\n	+ Rule-based system class\n	+ Other relevant classes (e.g., data processing, visualization)\n* Main functions:\n	+ Entry point for the program\n	+ Functions for rule evaluation and inference\n\n**Additional Requirements:**\n\n* Team size: 1-3 members\n* Proper commenting and organization of code\n* Two screenshots of test runs\n\n**Expert System vs. Regular Programming:**\n\n* Building an Expert System is different from regular programming in that it involves creating a knowledge-based system that can reason and make decisions based on rules and data.\n\n**AI Tool Usage (if applicable):**\n\n* If AI tools were used, ensure that code was not copied without understanding by:\n	+ Reviewing documentation and tutorials\n	+ Testing and verifying the code\n	+ Modifying the code to fit specific project needs\n\n────────────────────────────────────────\n📊 3 parts from DB  •  🤖 llama3\n💡 Would you like to borrow this book?', '2026-05-14 18:49:51'),
(541, 118, 'user', 'أين المكتبة', '2026-05-14 20:13:38'),
(542, 118, 'bot', '🗺️ المكتبة موجودة في المبنى الرئيسي. للمساعدة في التوجيه، تواصل معنا مباشرة.', '2026-05-14 20:13:38'),
(543, 118, 'user', 'شكرا', '2026-05-14 20:13:47'),
(544, 118, 'bot', '📍 تقع المكتبة في المبنى الرئيسي، الطابق الأول. يمكنك العثور علينا على الخريطة بالبحث عن اسم مؤسستك.', '2026-05-14 20:13:47'),
(545, 118, 'user', 'شكرا', '2026-05-14 20:13:53'),
(546, 118, 'bot', 'لا شكر على واجب! أنا هنا من أجلك 🌟', '2026-05-14 20:13:53'),
(547, 119, 'user', 'ما ساعات العمل', '2026-05-14 21:52:58'),
(548, 119, 'bot', '🕐 أوقات عمل المكتبة:\nالأحد - الخميس: 8:00 ص – 8:00 م\nالجمعة: مغلق\nالسبت: 9:00 ص – 5:00 م', '2026-05-14 21:52:58'),
(549, 120, 'user', 'hi', '2026-05-15 21:22:11'),
(550, 120, 'bot', 'Welcome! I\'m here to help you with anything library-related 📚', '2026-05-15 21:22:11'),
(551, 120, 'user', 'what can you do', '2026-05-15 21:22:20'),
(552, 120, 'bot', '📚 My services include:\n🔍 Book Search\n📝 Text Summarization\n💡 Book Recommendations\n📖 Book Borrowing\nℹ️ Book Information\n🔄 Loan Renewal\n📥 Book Returns\n🕐 Library Hours\n📍 Library Location\n📋 Library Rules\n\nChoose what you need and I\'ll be right there!', '2026-05-15 21:22:20'),
(569, 123, 'user', 'اهلا', '2026-05-17 22:12:34'),
(570, 123, 'bot', 'صباح الخير! أنا هنا لمساعدتك في كل ما يتعلق بالكتب 📖', '2026-05-17 22:12:34'),
(571, 123, 'user', 'اريد كتاب حول علوم الحاسوب', '2026-05-17 22:16:52'),
(572, 123, 'bot', 'أهلاً! أحب أن أستعين بكتابات العلوم الحاسوبية. يوجد لدينا الكثير من الكتب الرائعة في هذا المجال. ما هو مستوى معانيتك؟ هل تريد كتاباً شاملًا أو متخصصًا في مجال معين مثل البرمجة أو الأمن المعلوماتي؟', '2026-05-17 22:16:52'),
(573, 123, 'user', 'كتاب', '2026-05-17 22:21:49'),
(574, 123, 'bot', 'بكل سرور! ما الكتاب الذي تودّ إيجاده؟', '2026-05-17 22:21:49'),
(575, 123, 'user', 'اريد كتاب في مجال معين', '2026-05-17 22:22:07'),
(576, 123, 'bot', '❌ لم أجده. جرب اسماً مختلفاً أو اكتب \'لا\' للإلغاء.', '2026-05-17 22:22:07'),
(577, 123, 'user', 'لا', '2026-05-17 22:22:11'),
(578, 123, 'bot', 'حسناً، تم الإلغاء. هل هناك شيء آخر يمكنني مساعدتك به؟ 😊', '2026-05-17 22:22:11'),
(579, 123, 'user', 'اريد كتاب في مجال  معين', '2026-05-17 22:22:19'),
(580, 123, 'bot', 'بكل سرور! ما الكتاب الذي تودّ إيجاده؟', '2026-05-17 22:22:19'),
(581, 123, 'user', 'لا', '2026-05-17 22:22:25'),
(582, 123, 'bot', '❌ لم أجده. جرب اسماً مختلفاً أو اكتب \'لا\' للإلغاء.', '2026-05-17 22:22:25'),
(583, 123, 'user', 'لا', '2026-05-17 22:22:26'),
(584, 123, 'bot', 'تمام! متى ما احتجتني أنا هنا 😊', '2026-05-17 22:22:26'),
(585, 123, 'user', 'ماهي البرمجة', '2026-05-17 22:22:33'),
(586, 123, 'bot', '📚 خدماتي تشمل:\n🔍 البحث عن الكتب\n📝 تلخيص النصوص\n💡 اقتراح كتب مناسبة\n📖 استعارة الكتب\nℹ️ معلومات عن الكتب\n🔄 تجديد الاستعارة\n📥 إرجاع الكتب\n🕐 ساعات العمل\n📍 موقع المكتبة\n📋 قواعد المكتبة\n\nاختر ما يناسبك وسأكون معك!', '2026-05-17 22:22:33'),
(587, 123, 'user', 'اانت غبي', '2026-05-17 22:22:44'),
(588, 123, 'bot', 'حسناً، تم الإلغاء. هل هناك شيء آخر يمكنني مساعدتك به؟ 😊', '2026-05-17 22:22:44'),
(589, 123, 'user', 'انت غبي', '2026-05-17 22:22:50'),
(590, 123, 'bot', 'تمام! متى ما احتجتني أنا هنا 😊', '2026-05-17 22:22:50'),
(591, 124, 'user', 'اهلا', '2026-05-17 22:50:42'),
(592, 124, 'bot', 'مرحباً! كيف يمكنني مساعدتك اليوم؟ 😊', '2026-05-17 22:50:42'),
(593, 124, 'user', 'ماهي مجالات الكتب الموجوذة', '2026-05-17 22:50:56'),
(594, 124, 'bot', '🗂️ يمكنني عرض قائمة الكتب! هل تريد:\n• كتب تصنيف معين (اكتب اسمه)\n• أم جميع الكتب (اكتب \'الكل\')', '2026-05-17 22:50:56'),
(595, 124, 'user', 'علوم الحاسوب', '2026-05-17 22:51:06'),
(596, 124, 'bot', '📚 قائمة الكتب — الصفحة 1 من 1 (الإجمالي: 1 كتاب)\n───────────────────────────────────\n1. 📖 Chatbot_Tools_and_Techniques_v4.3.docx\n    🏷️ التصنيف: علوم الحاسوب\n───────────────────────────────────\n', '2026-05-17 22:51:06'),
(597, 124, 'user', 'هل يمكنك تلخيص هدا الكتاب', '2026-05-17 22:57:51'),
(598, 124, 'bot', 'Sciences de l\'informatique!\n\nRegarding the book \"Chatbot_Tools_and_Techniques_v4.3.docx\" we previously discussed, I can summarize it for you:\n\nThis book explores various tools and techniques used in chatbot development, including natural language processing (NLP), machine learning (ML), and dialogue management. It provides a comprehensive overview of the latest trends and best practices in building conversational AI systems.\n\nWould you like me to recommend similar books or provide more information about this one?', '2026-05-17 22:57:51'),
(599, 124, 'user', 'جيد شكرا لك على تلخيص', '2026-05-17 23:09:12'),
(600, 124, 'bot', '📊 تلخيص كتاب \"Chatbot_Tools_and_Techniques_v4.3.docx\":\n\nالكتاب يتعلمك كيفية تصميم وتطوير بوتات.chat (أي روبوتات الكلام) باستخدام التقنيات وال الأدوات الحديثة. يغطي كتابنا الموضوعات التالية: بناء النماذج اللغوية، التحليل الطبيعي، التكنولوجيا الحديثة لغات البرمجة، تكنولوجيا النصوص و تحليل اللغة. هذا الكتاب مخصص لمن هو مهتم في تطوير البوتات.chat والراغب في التعلم عن التقنيات الحديثة في مجال علوم الحاسوب.', '2026-05-17 23:09:12'),
(601, 124, 'user', 'شكرا لك', '2026-05-17 23:09:55'),
(602, 124, 'bot', 'لا شكر على واجب! أنا هنا من أجلك 🌟', '2026-05-17 23:09:55'),
(603, 124, 'user', 'متى تكون المكتبة مفتوحة', '2026-05-17 23:15:13'),
(604, 124, 'bot', 'لم أتمكن من الرد الآن. اسألني عن الكتب أو خدمات المكتبة. 📚', '2026-05-17 23:15:13'),
(605, 125, 'user', 'السلام عليكم', '2026-05-18 15:29:07'),
(606, 125, 'bot', 'أهلاً بك في مكتبتنا الذكية! كيف أساعدك؟', '2026-05-18 15:29:07'),
(607, 125, 'user', 'مادا يمكن ان تقدم لي', '2026-05-18 15:29:19'),
(608, 125, 'bot', '📚 خدماتي تشمل:\n🔍 البحث عن الكتب\n📝 تلخيص النصوص\n💡 اقتراح كتب مناسبة\n📖 استعارة الكتب\nℹ️ معلومات عن الكتب\n🔄 تجديد الاستعارة\n📥 إرجاع الكتب\n🕐 ساعات العمل\n📍 موقع المكتبة\n📋 قواعد المكتبة\n\nاختر ما يناسبك وسأكون معك!', '2026-05-18 15:29:19'),
(609, 125, 'user', 'شكرا لك', '2026-05-18 15:29:25'),
(610, 125, 'bot', 'لا شكر على واجب! أنا هنا من أجلك 🌟', '2026-05-18 15:29:25'),
(611, 125, 'user', 'ماهي ساعات العمل للمكتبة', '2026-05-18 15:35:59'),
(612, 125, 'bot', 'ساعات العمل في مكتبتنا هي من 8:00 صباحاً إلى 5:00 مساءً، إبتداً من الأربعاء إلى الإثنين. ونحن مغلقة يومي الاثنين والجمعة. نرجو منكم زيارتنا خلال ساعات العمل للاستفادة من خدماتنا!', '2026-05-18 15:35:59'),
(613, 125, 'user', 'شكرا', '2026-05-18 16:40:26'),
(614, 125, 'bot', 'على الرحب والسعة! يسعدني دائماً مساعدتك 😊', '2026-05-18 16:40:26'),
(615, 125, 'user', 'هل يمكنك اقتراح كتاب لي', '2026-05-18 16:40:43'),
(616, 125, 'bot', '📚 ما هو المجال أو التخصص الذي تهتم به؟\n(مثال: تاريخ، علوم، روايات، برمجة، تنمية ذاتية...)', '2026-05-18 16:40:43'),
(617, 125, 'user', 'علوم الحاسوب', '2026-05-18 16:40:49'),
(618, 125, 'bot', '📚 إليك بعض الكتب المقترحة:\n📖 Chatbot_Tools_and_Techniques_v4.3.docx\n', '2026-05-18 16:40:49'),
(619, 125, 'user', 'شكرا', '2026-05-18 16:40:52'),
(620, 125, 'bot', 'الشكر لك على ثقتك بنا! هل تحتاج شيئاً آخر؟', '2026-05-18 16:40:52'),
(621, 125, 'user', 'انت غبي لا تفهم شيء', '2026-05-18 16:46:21'),
(622, 125, 'bot', 'لم أتمكن من الرد الآن. اسألني عن الكتب أو خدمات المكتبة. 📚', '2026-05-18 16:46:21'),
(623, 125, 'user', 'ماهي كتب اكثر طلبا', '2026-05-18 16:51:15'),
(624, 125, 'bot', 'عذراً إذا ما فهمت صح... سأحاول أن أكون أكثر فاعلية.\n\nكتب الأكثرطلباً في علوم الحاسوب:\n\n1. Introduction to Algorithms\n2. Computer Organization and Design\n3. Operating System Concepts\n4. Data Structures and Algorithms in Python\n5. Artificial Intelligence: A Modern Approach\n\nهل هذه المعلومات مفيدة؟', '2026-05-18 16:51:15'),
(625, 125, 'user', 'حسنا ذكرني بخدماتك', '2026-05-18 16:58:06'),
(626, 125, 'bot', 'شكراً لثقتك بنا! أكثر الكتب طلباً في مكتبة جامعة UTMB هي:\n\n* كتب عن الطب والرعاية الصحية\n* كتب عن العلوم والتكنولوجيا\n* كتب عن النظرية والفلسفة\n\nيمكنك أن تطلب كتابspecific أو أن تنتقل إلى صفحه البحث للاستكشاف.', '2026-05-18 16:58:06'),
(627, 125, 'user', 'اريد استعارة كتاب', '2026-05-18 17:46:22'),
(628, 125, 'bot', '📖 ما اسم الكتاب الذي ترغب في استعارته؟', '2026-05-18 17:46:22'),
(629, 125, 'user', 'file', '2026-05-18 17:46:26'),
(630, 125, 'bot', '✅ Loan request registered:\n📖 file.pdf\n', '2026-05-18 17:46:26'),
(631, 125, 'user', 'شكرا لك', '2026-05-18 17:46:32'),
(632, 125, 'bot', 'مرحباً بك في أي وقت! هل هناك شيء آخر؟', '2026-05-18 17:46:32'),
(633, 125, 'user', 'لا شكرا', '2026-05-18 18:04:58'),
(634, 125, 'bot', 'حسناً، تم الإلغاء. هل هناك شيء آخر يمكنني مساعدتك به؟ 😊', '2026-05-18 18:04:58'),
(635, 125, 'user', 'اريد قائمة الخدمات', '2026-05-18 21:52:48'),
(636, 125, 'bot', '📚 هل تريد عرض جميع الكتب أم كتب تصنيف معين؟\nاكتب اسم التصنيف أو اكتب \'الكل\' لعرض جميع الكتب.', '2026-05-18 21:52:48'),
(637, 125, 'user', 'كل', '2026-05-18 21:52:56'),
(638, 125, 'bot', '📚 قائمة الكتب — الصفحة 1 من 1 (الإجمالي: 2 كتاب)\n───────────────────────────────────\n1. 📖 Chatbot_Tools_and_Techniques_v4.3.docx\n    🏷️ التصنيف: علوم الحاسوب\n2. 📖 file.pdf\n    🏷️ التصنيف: علوم الحاسوب\n───────────────────────────────────\n', '2026-05-18 21:52:56'),
(639, 125, 'user', 'شكرا', '2026-05-18 21:53:06'),
(640, 125, 'bot', 'لا شكر على واجب! أنا هنا من أجلك 🌟', '2026-05-18 21:53:06'),
(641, 125, 'user', 'ماهي خدمات', '2026-05-18 21:53:11'),
(642, 125, 'bot', '📚 خدماتي تشمل:\n🔍 البحث عن الكتب\n📝 تلخيص النصوص\n💡 اقتراح كتب مناسبة\n📖 استعارة الكتب\nℹ️ معلومات عن الكتب\n🔄 تجديد الاستعارة\n📥 إرجاع الكتب\n🕐 ساعات العمل\n📍 موقع المكتبة\n📋 قواعد المكتبة\n\nاختر ما يناسبك وسأكون معك!', '2026-05-18 21:53:11'),
(643, 125, 'user', 'اخبرني حول قواعد المكتبة', '2026-05-18 21:53:23'),
(644, 125, 'bot', 'ℹ️ الكتاب المذكور: 📖 استعارة الكتب\nهل تريد استعارته أو تلخيصه؟', '2026-05-18 21:53:23');

-- --------------------------------------------------------

--
-- Structure de la table `users`
--

CREATE TABLE `users` (
  `id` int(11) NOT NULL,
  `name` varchar(20) DEFAULT NULL,
  `email` varchar(150) NOT NULL,
  `password` varchar(255) NOT NULL,
  `role` varchar(20) DEFAULT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Déchargement des données de la table `users`
--

INSERT INTO `users` (`id`, `name`, `email`, `password`, `role`) VALUES
(2, 'vini brazil', 'fedlaoui@gmail.com', '$2b$12$7erpdfXJ4dTkHXW.Cd.FgukTwi1NIemtYOCpW62BwuRh6TfOato6u', NULL),
(4, 'عاشور العاشر', 'achour@gmail.com', '$2b$12$ShQpdZY9C.39xk/XVyXmWOTRIBi6vh12/mSl9ZsB4P2I7RNXSZ/3q', NULL);

--
-- Index pour les tables déchargées
--

--
-- Index pour la table `book`
--
ALTER TABLE `book`
  ADD PRIMARY KEY (`id`);

--
-- Index pour la table `chunks`
--
ALTER TABLE `chunks`
  ADD PRIMARY KEY (`id`),
  ADD KEY `document_id` (`document_id`);

--
-- Index pour la table `conversations`
--
ALTER TABLE `conversations`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_user_email` (`user_email`);

--
-- Index pour la table `messages`
--
ALTER TABLE `messages`
  ADD PRIMARY KEY (`id`),
  ADD KEY `idx_conversation` (`conversation_id`);

--
-- Index pour la table `users`
--
ALTER TABLE `users`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `email` (`email`);

--
-- AUTO_INCREMENT pour les tables déchargées
--

--
-- AUTO_INCREMENT pour la table `book`
--
ALTER TABLE `book`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=3;

--
-- AUTO_INCREMENT pour la table `chunks`
--
ALTER TABLE `chunks`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=51;

--
-- AUTO_INCREMENT pour la table `conversations`
--
ALTER TABLE `conversations`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=126;

--
-- AUTO_INCREMENT pour la table `messages`
--
ALTER TABLE `messages`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=645;

--
-- AUTO_INCREMENT pour la table `users`
--
ALTER TABLE `users`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=5;

--
-- Contraintes pour les tables déchargées
--

--
-- Contraintes pour la table `chunks`
--
ALTER TABLE `chunks`
  ADD CONSTRAINT `chunks_ibfk_1` FOREIGN KEY (`document_id`) REFERENCES `book` (`id`) ON DELETE CASCADE;

--
-- Contraintes pour la table `messages`
--
ALTER TABLE `messages`
  ADD CONSTRAINT `messages_ibfk_1` FOREIGN KEY (`conversation_id`) REFERENCES `conversations` (`id`) ON DELETE CASCADE;
COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
