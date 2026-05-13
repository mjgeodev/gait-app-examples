fetch('config.json')
    .then((response) => response.json())
    .then((configJSON) => {
        require([
            'esri/config',
            'esri/Map',
            'esri/WebMap',
            'esri/views/MapView',
            'esri/widgets/Popup',
            'esri/layers/GeoJSONLayer',
            'esri/identity/IdentityManager'
        ], function (
            esriConfig,
            Map,
            WebMap,
            MapView,
            Popup,
            GeoJSONLayer,
            IdentityManager
        ) {
            const documentArray = [];
            const globalAliases = configJSON.aliases || {};
            // const layerAliases = configJSON.layers;
            //   const fieldInfo = Object.entries(aliases).map(([fieldName, label]) => ({
            //     fieldName: fieldName,
            //     label: label
            //   }));

            initSpeechToText(
                configJSON.speechRecognition?.autoSend || false,
                configJSON.speechRecognition?.gracePeriodMs || 1500
            );

            document.getElementById('chatTitle').textContent =
                configJSON.header?.title || 'GenAI Toolkit';
            document.getElementById('chatInput').placeholder =
                configJSON.header?.placeholder || 'What do you want to see?';

            esriConfig.applicationName = 'GAIT';

            if (configJSON.apiKey) {
                esriConfig.apiKey = configJSON.apiKey;
            }
            if (configJSON.portalUrl) {
                esriConfig.portalUrl = configJSON.portalUrl;
            }

            let map;
            if (configJSON.webmap) {
                map = new WebMap({
                    portalItem: {id: configJSON.webmap}
                });
            } else {
                const basemap = configJSON?.basemap || 'dark-gray';
                map = new Map({
                    basemap: basemap
                });
            }

            const view = new MapView({
                map: map,
                container: 'chatMap',
                center: configJSON.map?.defaults?.center || [0, 0],
                zoom: configJSON.map?.defaults?.zoom || 2,
                ui: {
                    components: ['attribution'] // Only show attribution, remove zoom controls
                },
                popup: new Popup({
                    defaultPopupTemplateEnabled: true
                })
            });

            function showWorkingLabel() {
                renderChatMessage('ai', '');
            }

            function hideWorkingLabel() {
                const loadingSpan =
                    document.getElementsByClassName('loading-response')?.[0];
                if (loadingSpan) {
                    loadingSpan.parentElement.parentElement.parentElement.remove();
                }
            }

            function clearTable() {
                // const tableHead = document.getElementById("chatHead");
                // const tableBody = document.getElementById("chatBody");
                // tableHead.innerHTML = "";
                // tableBody.innerHTML = "";
                const chatLogContainer = document.getElementById('chatLog');
                chatLogContainer.innerHTML = '';
            }

            function displayTable(data, layerTitle) {
                const table = document.createElement('table');
                table.classList.add('styled-table');

                const tableHead = document.createElement('thead');
                const tableHeadRow = document.createElement('tr');
                const tableBody = document.createElement('tbody');

                tableHead.appendChild(tableHeadRow);
                table.appendChild(tableHead);
                table.appendChild(tableBody);

                const aliases = {
                    // ...(layerAliases?.[layerTitle] || {}),
                    ...(globalAliases || {})
                };

                if (Array.isArray(data) && data.length > 0) {
                    // Get keys from the first object in the data array for table headers
                    const headers = Object.keys(data[0]);
                    headers.forEach((header) => {
                        const th = document.createElement('th');
                        let textContent = aliases[header.toLowerCase()] || header;
                        th.textContent = textContent.replace(/_/g, ' ');
                        th.className = 'chat-th-td';
                        tableHeadRow.appendChild(th);
                    });

                    // Populate table rows with data
                    data.forEach((item) => {
                        const tr = document.createElement('tr');
                        headers.forEach((header) => {
                            const td = document.createElement('td');
                            td.textContent = item[header];
                            td.className = 'chat-th-td';
                            tr.appendChild(td);
                        });
                        tableBody.appendChild(tr);
                    });
                } else {
                    const tr = document.createElement('tr');
                    const td = document.createElement('td');
                    td.textContent =
                        'No data is available or data is not an array instance :-(';
                    tr.appendChild(td);
                    tableBody.appendChild(tr);
                }

                onMessageFinishedLoading(table);
            }

            function fetchGetHealth() {
                showWorkingLabel();
                fetch('/health', {
                    method: 'GET'
                })
                    .then((response) => response.json())
                    .then((data) => {
                        displayTable([data]);
                    })
                    .catch((error) => {
                        console.error('Error:', error);
                        displayTable([{error: 'An error occurred. Please try again.'}]);
                    });
            }

            function clearLayers() {
                view.popup.close();
                map.layers.forEach((layer) => {
                    if (layer.type === 'geojson') {
                        map.remove(layer);
                    }
                });
            }

            function displayGeoJSON(response) {
                const geojson = response.data;
                const layerName = response.meta;
                let popupTemplate = {};
                let renderer = {};
                // Check if layerName exists in configJSON.layers dictionary
                const layerConfig = configJSON.layers?.[layerName];
                if (layerConfig && layerConfig.renderer) {
                    renderer = layerConfig.renderer;
                }
                if (layerConfig && layerConfig.popupTempalte) {
                    popupTemplate = layerConfig.popupTemplate;
                }
                const geojsonLayer = new GeoJSONLayer({
                    url: URL.createObjectURL(
                        new Blob([JSON.stringify(geojson)], {type: 'application/json'})
                    ),
                    title: layerName,
                    popupEnabled: true,
                    labelsVisible: true,
                    ...(popupTemplate ? { popupTemplate } : {}),
                    ...(renderer ? { renderer } : {})
                });

                geojsonLayer
                    .when(() => {
                        return geojsonLayer.queryExtent();
                    })
                    .then((response) => {
                        onMessageFinishedLoading('Please see result on the map');
                        view.goTo(response.extent);
                    });

                clearLayers();
                map.add(geojsonLayer);
            }

            function fetchPostComplete(question) {
                showWorkingLabel();

                fetch(`/execute?question=${encodeURIComponent(question)}`, {
                    method: 'GET'
                })
                    .then((response) => response.json())
                    .then((response) => {
                        // const question = response?.question;
                        const sql = response?.sql;
                        const data = response?.data;
                        // console.log(response?.dtype)
                        // console.log(response?.meta)
                        if (configJSON?.debug && sql) {
                            renderChatMessage('debug', sql);
                        }
                        if (Array.isArray(data)) {
                            displayTable(data, response?.meta);
                        } else if (typeof data === 'object') {
                            documentArray.push(response);
                            displayGeoJSON(response);
                        } else if (typeof data === 'string') {
                            onMessageFinishedLoading(data);
                        } else {
                            throw Error('Missing response data');
                        }
                    })
                    .catch((error) => {
                        console.error('Error:', error);
                        displayTable([{error: 'An error occurred. Please try again.'}]);
                    });
            }

            /**
             * @param {String} author Message sender ('ai' or 'user')
             * @param {String | HTMLElement} message Inner contents of the chat message
             */
            function renderChatMessage(author, message) {
                const chatLogContainer = document.getElementById('chatLog');
                if (!chatLogContainer || !author) return;

                const authorClass = `${author}-message`;
                const messageElement = document.createElement('div');
                messageElement.classList.add(...[authorClass, 'message']);

                const innerMessageContainer = document.createElement('div');
                messageElement.appendChild(innerMessageContainer);

                const innerMessageElement = document.createElement('div');
                innerMessageElement.classList.add('inner-message');
                innerMessageContainer.appendChild(innerMessageElement);

                // Only allow the message to be composed of custom HTML if the message is from IDRIS
                if (author === 'ai') {
                    innerMessageContainer.classList.add('inner-message-container');
                    if (message) {
                        if (typeof window.DOMPurify !== 'undefined') {
                            innerMessageElement.innerHTML = DOMPurify.sanitize(message);
                        } else {
                            innerMessageElement.textContent = message;
                        }
                    } else {
                        const loadingSpan = document.createElement('span');
                        loadingSpan.classList.add('loading-response');
                        innerMessageElement.appendChild(loadingSpan);
                    }
                } else {
                    innerMessageElement.innerText = message;
                }

                chatLogContainer.appendChild(messageElement);

                scrollChatToBottom();
            }

            /**
             * Replace Loading/Working message with response from server
             * @param {String | HTMLElement} response Inner contents of the chat message
             * @returns
             */
            function onMessageFinishedLoading(response) {
                const allLoaders = document.getElementsByClassName('loading-response');
                const lastLoader =
                    document.getElementsByClassName('loading-response')?.[
                    allLoaders.length - 1
                        ];
                const messageContainer = lastLoader?.parentElement;
                if (!messageContainer) return;
                if (!response) {
                    messageContainer.remove();
                } else {
                    if (typeof response === 'object') {
                        messageContainer.innerHTML = '';
                        messageContainer.appendChild(response);
                    } else {
                        if (typeof window.DOMPurify !== 'undefined') {
                            messageContainer.innerHTML = DOMPurify.sanitize(response);
                        } else {
                            messageContainer.textContent = response;
                        }
                        // Add a non-visual data attribute to track GeoJSON document count
                        // Use the HTML5 `dataset` property to add a custom data attribute to the container.
                        messageContainer.dataset.documentIndex = String(
                            documentArray.length
                        );
                        messageContainer.style.cursor = 'zoom-in';
                        messageContainer.style.textDecoration = 'underline';
                        messageContainer.addEventListener('click', function () {
                            const index = parseInt(this.dataset?.documentIndex || '0') - 1;
                            if (index >= 0 && index < documentArray.length) {
                                displayGeoJSON(documentArray[index]);
                            }
                            return true;
                        });
                    }
                    scrollChatToBottom();
                }
            }

            function scrollChatToBottom() {
                // Auto-scroll to bottom of container, so user can see latest chat
                const chatLogContainer = document.getElementById('chatLog');
                const chatContainer = chatLogContainer.parentElement;
                chatContainer.scrollTop = chatContainer.scrollHeight;
            }

            function handleSubmitChatInput(event) {
                // Accept enter key or manual click of the send button
                // event.srcElement
                if (
                    (event.target.id === 'chatInput' && event.key === 'Enter') ||
                    (event.target.id === 'sendChatIcon' && !event.key)
                ) {
                    const chatInputElem = document.getElementById('chatInput');
                    let chatInput = chatInputElem.value?.trim();
                    if (chatInput) {
                        renderChatMessage('user', chatInput);
                        chatInput = chatInput.replace(
                            /heat\s*maps?|hot\s*spots?/gi,
                            'heatmap'
                        );
                        chatInputElem.value = '';
                        switch (chatInput) {
                            case '/clear':
                                documentArray.length = 0;
                                clearLayers();
                                clearTable();
                                break;
                            case '/health':
                                fetchGetHealth();
                                break;
                            case '/show':
                                showWorkingLabel();
                                break;
                            case '/hide':
                                hideWorkingLabel();
                                break;
                            case '':
                                break;
                            default:
                                fetchPostComplete(chatInput);
                                break;
                        }
                    }
                }
            }

            document
                .getElementById('chatInput')
                .addEventListener('keydown', handleSubmitChatInput);
            document
                .getElementById('sendChatIcon')
                .addEventListener('click', handleSubmitChatInput);
        });
    })
    .catch((err) => {
        console.error('Failed to load the config file:', err);
    });

const initSpeechToText = (autoSend = false, gracePeriod = 1500) => {
    let SpeechRecognition =
        window.SpeechRecognition || window.webkitSpeechRecognition;
    let SpeechRecognitionEvent =
        window.SpeechRecognitionEvent || window.webkitSpeechRecognitionEvent;

    const speechBtn = document.getElementById('input-speech-btn');
    const inputText = document.getElementById('chatInput');
    const originalPlaceholder = inputText.placeholder;

    // Confirm Browser Support
    if (!SpeechRecognition || !SpeechRecognitionEvent) {
        console.error('This browser does not support the Web Speech API');
        speechBtn.style.cursor = 'not-allowed';
        speechBtn.style.border = 'none';
        speechBtn.title = 'This browser does not support Speech to Text';
        return;
    }

    // Speech Recognition Config
    let recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.lang = 'en-us';
    recognition.interimResults = true;

    let gracePeriodTimeout;
    let isListening = false;
    let finalTranscript = [];

    // Event Handling
    const activateVoice = () => {
        isListening = true;
        recognition.start();

        inputText.value = '';
        inputText.placeholder = 'listening...';
        speechBtn.classList.remove('speechRecognitionInactive');
        speechBtn.classList.add('speechRecognitionActive');
    };

    const deactivateVoice = () => {
        isListening = false;
        recognition.stop();

        inputText.placeholder = originalPlaceholder;
        speechBtn.classList.remove('speechRecognitionActive');
        speechBtn.classList.add('speechRecognitionInactive');
    };

    speechBtn.onclick = () => {
        if (isListening) {
            deactivateVoice();
        } else {
            activateVoice();
        }
    };

    // When user is done speaking
    recognition.onend = () => {
        if (isListening) {
            clearTimeout(gracePeriodTimeout);

            // Set a grace period before Speech API determines user is finished speaking
            gracePeriodTimeout = setTimeout(() => {
                deactivateVoice();

                if (finalTranscript) {
                    inputText.value = finalTranscript.join(' ');
                    finalTranscript = [];

                    if (autoSend) {
                        const sendButton = document.getElementById('sendChatIcon');
                        sendButton.click();
                    }
                }
            }, gracePeriod);

            // Restart recognition within the grace period
            recognition.start();
        }
    };

    // As speech segments are transcribed...
    recognition.onresult = (event) => {
        let transcript = '';
        let isFinal = false;
        for (let i = 0; i < event.results.length; i++) {
            transcript += event.results[i][0].transcript;
            if (event.results?.[i]?.isFinal) {
                isFinal = true;
            }
        }

        if (transcript && isListening) {
            inputText.value = finalTranscript
                ? `${finalTranscript.join(' ')} ${transcript}`
                : transcript;

            if (isFinal) {
                finalTranscript.push(transcript);
            }
        }
    };
};
